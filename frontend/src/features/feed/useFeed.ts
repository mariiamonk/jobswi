import { useEffect, useRef, useState } from 'react'
import { request, messageOf } from '../../api/client'
import type { Card, Feed, Decision } from '../../api/types'
import { useNotice } from '../../shared/hooks'
import { demoFeed, updateDemo } from './demo'

export type Filters = { profile: string; min: string; max: string; radius: number }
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
          radius_m: String(filters.radius),
          pages_per_batch: '3',
        })
        if (min) params.set('salary_min', min)
        if (max) params.set('salary_max', max)
        const data = await request<Feed>('/vacancies/feed?' + params, { signal })
        if (signal.aborted) return
        if (data.warning) notify(data.warning, true)
        setBatch({ items: data.items, more: data.has_more, next: data.next_page ?? page + 1 })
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
        await request('/vacancies/' + card.id + '/decision', { method: 'PUT', body: { decision } })
      if (batch.items.length === 1 && batch.more) next(batch.next)
      else setBatch({ ...batch, items: batch.items.slice(1) })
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
