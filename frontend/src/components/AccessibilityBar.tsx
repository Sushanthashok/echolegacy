import React from 'react'
import { Type, Contrast, Info } from 'lucide-react'
import { useAccessibilityStore } from '../store/accessibilityStore'

export const AccessibilityBar: React.FC = () => {
  const { largeText, highContrast, toggleLargeText, toggleHighContrast } = useAccessibilityStore()

  return (
    <div className="accessibility-bar" role="toolbar" aria-label="Accessibility options">
      <Info size={14} style={{ color: 'var(--color-text-muted)' }} />
      <span style={{ color: 'var(--color-text-muted)', fontSize: 12 }}>Accessibility:</span>

      <button
        className={`btn btn-sm ${largeText ? 'btn-primary' : 'btn-ghost'}`}
        onClick={toggleLargeText}
        aria-pressed={largeText}
        aria-label="Toggle large text"
        title="Toggle large text"
      >
        <Type size={13} />
        Large Text
      </button>

      <button
        className={`btn btn-sm ${highContrast ? 'btn-primary' : 'btn-ghost'}`}
        onClick={toggleHighContrast}
        aria-pressed={highContrast}
        aria-label="Toggle high contrast"
        title="Toggle high contrast"
      >
        <Contrast size={13} />
        High Contrast
      </button>
    </div>
  )
}
