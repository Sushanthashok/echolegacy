import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface AccessibilityState {
  largeText: boolean
  highContrast: boolean
  toggleLargeText: () => void
  toggleHighContrast: () => void
}

function applyAttributes(largeText: boolean, highContrast: boolean) {
  if (typeof document !== 'undefined') {
    document.documentElement.setAttribute('data-large-text', String(largeText))
    document.documentElement.setAttribute('data-high-contrast', String(highContrast))
  }
}

export const useAccessibilityStore = create<AccessibilityState>()(
  persist(
    (set, get) => ({
      largeText: false,
      highContrast: false,
      toggleLargeText: () => {
        const next = !get().largeText
        set({ largeText: next })
        applyAttributes(next, get().highContrast)
      },
      toggleHighContrast: () => {
        const next = !get().highContrast
        set({ highContrast: next })
        applyAttributes(get().largeText, next)
      },
    }),
    {
      name: 'echolegacy-accessibility',
      onRehydrateStorage: () => (state) => {
        if (state) {
          applyAttributes(state.largeText, state.highContrast)
        }
      },
    }
  )
)
