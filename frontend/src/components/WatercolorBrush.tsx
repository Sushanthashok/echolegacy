import React from 'react'

interface WatercolorBrushProps {
  width?: number
  centered?: boolean
}

export const WatercolorBrush: React.FC<WatercolorBrushProps> = ({
  width = 250,
  centered = false,
}) => (
  <svg
    width={width}
    height={12}
    viewBox="0 0 260 14"
    fill="none"
    aria-hidden="true"
    style={{
      display: 'block',
      margin: centered ? '4px auto 12px' : '4px 0 12px',
      pointerEvents: 'none',
    }}
  >
    <path
      d="M4 9.5C48 4.2 128 3.6 188 6.4C215 7.6 238 6.8 256 4.8"
      stroke="rgba(14, 116, 144, 0.52)"
      strokeWidth="6.5"
      strokeLinecap="round"
    />
    <path
      d="M16 10.6C76 7.4 156 6.8 232 8.2"
      stroke="rgba(56, 163, 194, 0.36)"
      strokeWidth="3"
      strokeLinecap="round"
    />
  </svg>
)
