import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { FamilySummary } from '../api/families'

interface User { id: string; email: string; name: string; role: string }

interface AuthState {
  token: string | null
  refreshToken: string | null
  mediaToken: string | null
  user: User | null
  families: FamilySummary[]
  activeFamilyId: string | null
  isAuthenticated: boolean
  login: (
    token: string,
    user: User,
    families?: FamilySummary[],
    refreshToken?: string | null,
    mediaToken?: string | null
  ) => void
  logout: () => void
  setUser: (user: User) => void
  setTokens: (token: string, refreshToken?: string | null, mediaToken?: string | null) => void
  setMediaToken: (mediaToken: string | null) => void
  setFamilies: (families: FamilySummary[]) => void
  setActiveFamily: (familyId: string | null) => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      token: null,
      refreshToken: null,
      mediaToken: null,
      user: null,
      families: [],
      activeFamilyId: null,
      isAuthenticated: false,
      login: (token, user, families = [], refreshToken = null, mediaToken = null) => {
        const currentActive = get().activeFamilyId
        const stillValid = families.some(f => f.id === currentActive)
        const nextActive = stillValid ? currentActive : (families[0]?.id ?? null)
        set({
          token,
          refreshToken,
          mediaToken,
          user,
          families,
          activeFamilyId: nextActive,
          isAuthenticated: true,
        })
      },
      logout: () =>
        set({
          token: null,
          refreshToken: null,
          mediaToken: null,
          user: null,
          families: [],
          activeFamilyId: null,
          isAuthenticated: false,
        }),
      setUser: (user) => set({ user }),
      setTokens: (token, refreshToken, mediaToken) =>
        set((state) => ({
          token,
          refreshToken: refreshToken !== undefined ? refreshToken : state.refreshToken,
          mediaToken: mediaToken !== undefined ? mediaToken : state.mediaToken,
        })),
      setMediaToken: (mediaToken) => set({ mediaToken }),
      setFamilies: (families) => {
        const currentActive = get().activeFamilyId
        const stillValid = families.some(f => f.id === currentActive)
        set({ families, activeFamilyId: stillValid ? currentActive : (families[0]?.id ?? null) })
      },
      setActiveFamily: (familyId) => set({ activeFamilyId: familyId }),
    }),
    {
      name: 'echolegacy-auth',
      partialize: (state) => ({
        token: state.token,
        refreshToken: state.refreshToken,
        mediaToken: state.mediaToken,
        user: state.user,
        families: state.families,
        activeFamilyId: state.activeFamilyId,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)
