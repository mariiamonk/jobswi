import { createContext, useContext } from 'react'
import { useOutletContext } from 'react-router-dom'
import type { User } from '../api/types'

export type WorkspaceContext = {
  user: User | null
  preview: boolean
  rename: (name: string | null) => void
  logout: () => Promise<void>
}

export const useWorkspace = () => useOutletContext<WorkspaceContext>()
export const NoticeContext = createContext<(text: string, error?: boolean) => void>(() => {})
export const useNotice = () => useContext(NoticeContext)
