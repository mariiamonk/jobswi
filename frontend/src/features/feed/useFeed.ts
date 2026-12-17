import { useEffect, useRef, useState } from 'react'
import { request, messageOf } from '../../api/client'
import type { Card, Feed, Decision } from '../../api/types'
import { useNotice } from '../../shared/hooks'
import { demoFeed, updateDemo } from './demo'

export type Filters = { profile: string; min: string; max: string; radius: number; source?: string }
type Batch = { items: Card[]; more: boolean; next: number; error?: string }

export function useFeed(filters: Filters, preview: boolean) {
  const [offset, setOffset] = useState({ page: 0 })
  const [batch, setBatch] = useState<Batch>()
  const [saving, setSaving] = useState(false)
  const lock = useRef(false)
  const notify = useNotice()
  const card = batch?.items[0]

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    async function load() {
      const { profile, min, max } = filters
      if (preview) {
        setBatch({ items: demoFeed(min, max), more: false, next: 0 })
        return
      }
      const page = offset.page
      try {
        const params = new URLSearchParams({
          preference_id: profile,
          page: String(page),
          per_page: '20',
          source: filters.source || 'all',
          radius_m: String(filters.radius),
          pages_per_batch: '3',
        })
        if (min) params.set('salary_min', min)
        if (max) params.set('salary_max', max)
        const data = await request<Feed>('/vacancies/feed?' + params, { signal })
        if (signal.aborted) return
        if (data.warning) notify(data.warning, true)
        // With an explicit focus, check one leading candidate before it becomes visible.
        const first = data.items[0]
        if (data.check_first && first?.refine && first.ticket) {
          try {
            const checked = await request<
              Partial<Card> & { archived?: boolean; irrelevant?: boolean }
            >('/vacancies/refine', {
              method: 'POST',
              body: { ticket: first.ticket },
              signal,
            })
            if (signal.aborted) return
            if (checked.archived || checked.irrelevant) data.items.shift()
            else {
              data.items[0] = { ...first, ...checked, refine: false }
              data.items.sort((a, b) => (b.match_score ?? -1) - (a.match_score ?? -1))
            }
          } catch {
            if (signal.aborted) return
          }
        }
        const items = data.items.map((c, i) => ({ ...c, position: i + 1 }))
        setBatch({ items, more: data.has_more, next: data.next_page ?? page + 1 })
        // Enrich only the upcoming cards. Never replace the visible one.
        for (const candidate of items.slice(1, 6)) {
          if (signal.aborted || !candidate.refine || !candidate.ticket) continue
          try {
            const update = await request<
              Partial<Card> & { archived?: boolean; irrelevant?: boolean }
            >('/vacancies/refine', {
              method: 'POST',
              body: { ticket: candidate.ticket },
              signal,
            })
            if (signal.aborted) return
            setBatch((prev) => {
              if (!prev || !prev.items.slice(1).some((c) => c.ticket === candidate.ticket))
                return prev
              const head = prev.items[0]
              const tail = prev.items
                .slice(1)
                .filter(
                  (c) => !((update.archived || update.irrelevant) && c.ticket === candidate.ticket),
                )
                .map((c) => (c.ticket === candidate.ticket ? { ...c, ...update } : c))
                .sort((a, b) => (b.match_score ?? -1) - (a.match_score ?? -1))
                .map((c, i) => ({ ...c, position: (head.position ?? 1) + i + 1 }))
              return { ...prev, items: [head, ...tail] }
            })
          } catch {
            break
          }
        }
      } catch (err) {
        if (!signal.aborted) setBatch({ items: [], more: false, next: page, error: messageOf(err) })
      }
    }
    void load()
    return () => controller.abort()
  }, [filters, offset, preview, notify])

  function next(page = 0) {
    setBatch(undefined)
    setOffset({ page })
  }
  async function decide(decision: Decision) {
    if (!card || lock.current) return false
    lock.current = true
    setSaving(true)
    try {
      if (preview) updateDemo(card.id, decision)
      else
        await request('/vacancies/' + card.id + '/decision', {
          method: 'PUT',
          body: { decision, ticket: card.ticket, position: card.position },
        })
      if (batch.items.length === 1 && batch.more) next(batch.next)
      else
        setBatch((prev) =>
          prev?.items[0]?.id === card.id ? { ...prev, items: prev.items.slice(1) } : prev,
        )
      notify(decision === 'saved' ? 'Вакансия в избранном' : 'Вакансия пропущена')
      return true
    } catch (err) {
      notify(messageOf(err), true)
      return false
    } finally {
      lock.current = false
      setSaving(false)
    }
  }
  return { batch, card, saving, decide, next }
}
