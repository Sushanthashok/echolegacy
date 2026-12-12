import React from 'react'

/**
 * Hand-drawn pencil-sketch memory landscape with gentle ambient motion:
 * - Swaying ancestral memory tree with hanging photo frames (left)
 * - Slowly rotating sketched sun, drifting cloud, and gliding birds (top right)
 * - Ancestral family cottage on rolling hillside (bottom right)
 * - Gently breathing open memory storybook (bottom center)
 */
export const MemorySketchBackdrop: React.FC = () => {
  return (
    <div className="memory-sketch-backdrop" aria-hidden="true">
      <svg
        viewBox="0 0 1440 900"
        preserveAspectRatio="xMidYMid slice"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        style={{ width: '100%', height: '100%', display: 'block' }}
      >
        <defs>
          {/* Subtle pencil-hatch pattern for the sketched family cottage */}
          <pattern id="pencilHatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(28)">
            <line x1="0" y1="0" x2="0" y2="8" stroke="rgba(36, 82, 100, 0.22)" strokeWidth="1" />
          </pattern>
        </defs>

        {/* ── Rolling Hillside Ground Horizon (Bottom) ── */}
        <path
          d="M-20 835 C 240 815, 420 865, 760 855 C 1020 848, 1210 785, 1460 805"
          stroke="rgba(36, 82, 100, 0.34)"
          strokeWidth="1.7"
          strokeLinecap="round"
        />

        {/* ── Left: Swaying Ancestral Memory Tree + Hanging Photo Frames ── */}
        <g className="sketch-tree-sway" style={{ transformOrigin: '148px 895px' }}>
          {/* Organic double-contour trunk */}
          <path
            d="M126 900 C 134 740, 140 580, 134 420 C 130 330, 118 265, 132 195"
            stroke="rgba(30, 74, 92, 0.42)"
            strokeWidth="2"
            strokeLinecap="round"
          />
          <path
            d="M168 900 C 162 730, 158 560, 166 410 C 170 330, 178 265, 166 198"
            stroke="rgba(30, 74, 92, 0.42)"
            strokeWidth="2"
            strokeLinecap="round"
          />

          {/* Main Left & Right Branches */}
          <path
            d="M135 510 C 102 478, 72 442, 36 420"
            stroke="rgba(30, 74, 92, 0.38)"
            strokeWidth="1.7"
            strokeLinecap="round"
          />
          <path
            d="M133 385 C 94 352, 66 320, 44 275"
            stroke="rgba(30, 74, 92, 0.38)"
            strokeWidth="1.7"
            strokeLinecap="round"
          />
          <path
            d="M164 460 C 210 432, 248 408, 286 385"
            stroke="rgba(30, 74, 92, 0.38)"
            strokeWidth="1.7"
            strokeLinecap="round"
          />
          <path
            d="M165 340 C 218 308, 260 272, 304 226"
            stroke="rgba(30, 74, 92, 0.38)"
            strokeWidth="1.7"
            strokeLinecap="round"
          />
          <path
            d="M142 260 C 108 212, 84 185, 62 152"
            stroke="rgba(30, 74, 92, 0.36)"
            strokeWidth="1.6"
            strokeLinecap="round"
          />
          <path
            d="M160 250 C 192 206, 212 175, 232 140"
            stroke="rgba(30, 74, 92, 0.36)"
            strokeWidth="1.6"
            strokeLinecap="round"
          />

          {/* Crown & Leaf Medallions */}
          <circle cx="150" cy="172" r="24" stroke="rgba(30, 74, 92, 0.42)" strokeWidth="1.6" />
          <circle cx="151" cy="173" r="22" stroke="rgba(30, 74, 92, 0.2)" strokeWidth="1.1" />
          <circle cx="48" cy="142" r="20" stroke="rgba(30, 74, 92, 0.38)" strokeWidth="1.5" />
          <circle cx="242" cy="130" r="18" stroke="rgba(30, 74, 92, 0.38)" strokeWidth="1.5" />
          <circle cx="315" cy="214" r="21" stroke="rgba(30, 74, 92, 0.38)" strokeWidth="1.5" />
          <circle cx="36" cy="264" r="18" stroke="rgba(30, 74, 92, 0.36)" strokeWidth="1.5" />
          <circle cx="298" cy="376" r="16" stroke="rgba(30, 74, 92, 0.36)" strokeWidth="1.5" />

          {/* Hanging Sketched Memory Frames & Medallions */}
          <g className="sketch-charm-swing" style={{ transformOrigin: '68px 345px' }}>
            <line x1="68" y1="345" x2="68" y2="365" stroke="rgba(30, 74, 92, 0.34)" strokeWidth="1.2" />
            <rect
              x="48"
              y="365"
              width="40"
              height="42"
              rx="2"
              transform="rotate(-8 68 386)"
              stroke="rgba(30, 74, 92, 0.4)"
              strokeWidth="1.5"
              fill="rgba(255,255,255,0.45)"
            />
            <circle cx="68" cy="386" r="9" stroke="rgba(30, 74, 92, 0.32)" strokeWidth="1.2" />
          </g>

          <g className="sketch-charm-swing-alt" style={{ transformOrigin: '252px 404px' }}>
            <line x1="252" y1="404" x2="252" y2="424" stroke="rgba(30, 74, 92, 0.34)" strokeWidth="1.2" />
            <rect
              x="228"
              y="424"
              width="46"
              height="40"
              rx="2"
              transform="rotate(-11 251 444)"
              stroke="rgba(30, 74, 92, 0.4)"
              strokeWidth="1.5"
              fill="rgba(255,255,255,0.45)"
            />
            <rect
              x="235"
              y="431"
              width="32"
              height="24"
              rx="1"
              transform="rotate(-11 251 444)"
              stroke="rgba(30, 74, 92, 0.25)"
              strokeWidth="1.1"
            />
          </g>

          <g className="sketch-charm-swing" style={{ transformOrigin: '78px 456px' }}>
            <line x1="78" y1="456" x2="62" y2="516" stroke="rgba(30, 74, 92, 0.34)" strokeWidth="1.2" />
            <circle cx="56" cy="534" r="18" stroke="rgba(30, 74, 92, 0.38)" strokeWidth="1.5" fill="rgba(255,255,255,0.4)" />
          </g>
        </g>

        {/* ── Top Right: Drifting Cloud ── */}
        <g className="sketch-cloud">
          <path
            d="M1018 118 C 1002 118, 992 106, 998 94 C 1004 82, 1020 82, 1028 88 C 1034 70, 1062 66, 1076 80 C 1088 74, 1106 82, 1108 96 C 1122 98, 1124 118, 1106 118 Z"
            stroke="rgba(36, 82, 100, 0.34)"
            strokeWidth="1.6"
            strokeLinecap="round"
            strokeLinejoin="round"
            fill="rgba(255,255,255,0.45)"
          />
        </g>

        {/* ── Top Right Sky: Gliding Birds ── */}
        <g className="sketch-bird-1">
          <path
            d="M976 205 Q 988 193 998 205 Q 1008 194 1020 205"
            stroke="rgba(30, 74, 92, 0.42)"
            strokeWidth="1.6"
            strokeLinecap="round"
          />
        </g>
        <g className="sketch-bird-2">
          <path
            d="M1052 248 Q 1062 238 1070 248 Q 1078 238 1088 248"
            stroke="rgba(30, 74, 92, 0.4)"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
        </g>

        {/* ── Top Right: Hand-Sketched Sun with Rotating Rays ── */}
        <g transform="translate(1310, 238)">
          <g className="sketch-sun-spin">
            {/* Inner organic double circle */}
            <circle cx="0" cy="0" r="46" stroke="rgba(30, 74, 92, 0.42)" strokeWidth="1.7" />
            <circle cx="1.5" cy="-1" r="44" stroke="rgba(72, 148, 174, 0.35)" strokeWidth="1.2" />

            {/* 8 Hand-drawn radiating rays */}
            <line x1="0" y1="-60" x2="0" y2="-82" stroke="rgba(30, 74, 92, 0.4)" strokeWidth="1.6" strokeLinecap="round" />
            <line x1="0" y1="60" x2="0" y2="82" stroke="rgba(30, 74, 92, 0.4)" strokeWidth="1.6" strokeLinecap="round" />
            <line x1="-60" y1="0" x2="-82" y2="0" stroke="rgba(30, 74, 92, 0.4)" strokeWidth="1.6" strokeLinecap="round" />
            <line x1="60" y1="0" x2="82" y2="0" stroke="rgba(30, 74, 92, 0.4)" strokeWidth="1.6" strokeLinecap="round" />
            <line x1="-43" y1="-43" x2="-58" y2="-58" stroke="rgba(30, 74, 92, 0.36)" strokeWidth="1.5" strokeLinecap="round" />
            <line x1="43" y1="-43" x2="58" y2="-58" stroke="rgba(30, 74, 92, 0.36)" strokeWidth="1.5" strokeLinecap="round" />
            <line x1="-43" y1="43" x2="-58" y2="58" stroke="rgba(30, 74, 92, 0.36)" strokeWidth="1.5" strokeLinecap="round" />
            <line x1="43" y1="43" x2="58" y2="58" stroke="rgba(30, 74, 92, 0.36)" strokeWidth="1.5" strokeLinecap="round" />
          </g>
        </g>

        {/* ── Floating Gentle Olive Leaves ── */}
        <g className="sketch-leaf-float">
          <path
            d="M370 190 C 378 182, 390 184, 392 194 C 383 198, 374 196, 370 190 Z"
            stroke="rgba(26, 94, 118, 0.34)"
            strokeWidth="1.3"
            fill="rgba(56, 152, 182, 0.16)"
          />
          <path
            d="M1135 450 C 1143 442, 1154 444, 1156 454 C 1147 458, 1138 456, 1135 450 Z"
            stroke="rgba(26, 94, 118, 0.32)"
            strokeWidth="1.3"
            fill="rgba(56, 152, 182, 0.14)"
          />
        </g>

        {/* ── Bottom Center: Open Memory Storybook ── */}
        <g className="sketch-book-float" transform="translate(612, 818)">
          {/* Left Page */}
          <path
            d="M-190 22 C -128 2, -62 4, -2 22 L -4 64 C -64 48, -130 48, -194 64 Z"
            stroke="rgba(30, 74, 92, 0.42)"
            strokeWidth="1.7"
            strokeLinejoin="round"
            fill="rgba(255, 255, 255, 0.72)"
          />
          {/* Right Page */}
          <path
            d="M-2 22 C 62 4, 128 2, 192 22 L 195 64 C 130 48, 64 48, -4 64 Z"
            stroke="rgba(30, 74, 92, 0.42)"
            strokeWidth="1.7"
            strokeLinejoin="round"
            fill="rgba(255, 255, 255, 0.72)"
          />
          {/* Subtle page lines */}
          <path d="M-165 34 C -115 20, -64 21, -24 34" stroke="rgba(30, 74, 92, 0.22)" strokeWidth="1.1" />
          <path d="M22 34 C 66 21, 115 20, 166 34" stroke="rgba(30, 74, 92, 0.22)" strokeWidth="1.1" />
        </g>

        {/* ── Bottom Right: Ancestral Family Cottage ── */}
        <g transform="translate(1152, 616)">
          {/* Chimney */}
          <rect
            x="162"
            y="8"
            width="24"
            height="48"
            stroke="rgba(30, 74, 92, 0.42)"
            strokeWidth="1.6"
            fill="rgba(255,255,255,0.55)"
          />
          {/* Gentle Chimney Smoke Puffs */}
          <path
            className="sketch-smoke"
            d="M174 4 C 168 -10, 184 -20, 176 -36"
            stroke="rgba(68, 108, 124, 0.34)"
            strokeWidth="1.4"
            strokeLinecap="round"
          />

          {/* Main Cottage Walls */}
          <rect
            x="24"
            y="96"
            width="196"
            height="122"
            stroke="rgba(30, 74, 92, 0.44)"
            strokeWidth="1.8"
            fill="url(#pencilHatch)"
          />

          {/* Pitched Roof */}
          <path
            d="M0 100 L 122 18 L 244 100 Z"
            stroke="rgba(30, 74, 92, 0.46)"
            strokeWidth="1.9"
            strokeLinejoin="round"
            fill="rgba(240, 247, 250, 0.82)"
          />

          {/* Front Door */}
          <rect
            x="98"
            y="144"
            width="48"
            height="74"
            stroke="rgba(30, 74, 92, 0.44)"
            strokeWidth="1.6"
            fill="rgba(255,255,255,0.65)"
          />
          <circle cx="137" cy="182" r="2.5" fill="rgba(30, 74, 92, 0.45)" />

          {/* Left & Right Paned Windows */}
          <rect x="44" y="128" width="38" height="36" stroke="rgba(30, 74, 92, 0.4)" strokeWidth="1.5" fill="rgba(255,255,255,0.75)" />
          <line x1="63" y1="128" x2="63" y2="164" stroke="rgba(30, 74, 92, 0.3)" strokeWidth="1.1" />
          <line x1="44" y1="146" x2="82" y2="146" stroke="rgba(30, 74, 92, 0.3)" strokeWidth="1.1" />

          <rect x="162" y="128" width="38" height="36" stroke="rgba(30, 74, 92, 0.4)" strokeWidth="1.5" fill="rgba(255,255,255,0.75)" />
          <line x1="181" y1="128" x2="181" y2="164" stroke="rgba(30, 74, 92, 0.3)" strokeWidth="1.1" />
          <line x1="162" y1="146" x2="200" y2="146" stroke="rgba(30, 74, 92, 0.3)" strokeWidth="1.1" />

          {/* Porch Steps */}
          <line x1="82" y1="228" x2="162" y2="228" stroke="rgba(30, 74, 92, 0.38)" strokeWidth="1.6" strokeLinecap="round" />
          <line x1="74" y1="238" x2="170" y2="238" stroke="rgba(30, 74, 92, 0.34)" strokeWidth="1.6" strokeLinecap="round" />
          <line x1="66" y1="248" x2="178" y2="248" stroke="rgba(30, 74, 92, 0.28)" strokeWidth="1.6" strokeLinecap="round" />
        </g>
      </svg>
    </div>
  )
}
