/** Иллюстрация hero: банка мёда. Декоративный SVG без сетевых запросов. */
export function HeroIllustration({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 360 400"
      className={className}
      role="img"
      aria-label="Иллюстрация: банка натурального мёда"
    >
      <circle cx="180" cy="205" r="155" fill="#fff3c4" />
      <polygon points="300,60 325,74.4 325,103.2 300,117.6 275,103.2 275,74.4" fill="#ffe48a" opacity="0.7" />
      <polygon points="60,290 80,301.5 80,324.5 60,336 40,324.5 40,301.5" fill="#ffe48a" opacity="0.5" />

      {/* крышка */}
      <rect x="128" y="76" width="104" height="16" rx="8" fill="#4a3517" />
      <rect x="118" y="90" width="124" height="38" rx="14" fill="#33230f" />

      {/* стекло */}
      <path
        d="M112 128h136v212a26 26 0 0 1-26 26H138a26 26 0 0 1-26-26z"
        fill="#fffdf6"
        stroke="#e5d5b8"
        strokeWidth="5"
      />

      {/* мёд */}
      <path d="M112 178h136v162a26 26 0 0 1-26 26H138a26 26 0 0 1-26-26z" fill="#f5b301" />
      <path d="M112 178h136v10H112z" fill="#d99a00" opacity="0.45" />

      {/* блик стекла */}
      <rect x="128" y="146" width="12" height="170" rx="6" fill="#ffffff" opacity="0.4" />

      {/* капля мёда под крышкой */}
      <path d="M244 128c0 9 7 11 7 19a8 8 0 1 1-16 0c0-8 7-10 7-19z" fill="#f5b301" />

      {/* этикетка */}
      <polygon points="180,196 236,228 236,292 180,324 124,292 124,228" fill="#fdf6ec" stroke="#f5b301" strokeWidth="6" />
      <path d="M180 234c10.5 13.2 15.5 20.6 15.5 28.5a15.5 15.5 0 1 1-31 0c0-7.9 5-15.3 15.5-28.5z" fill="#f5b301" />
    </svg>
  );
}

/** Иллюстрация «О ферме»: ульи на пасеке. */
export function ApiaryIllustration({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 400 300"
      className={className}
      role="img"
      aria-label="Иллюстрация: ульи на пасеке"
    >
      {/* солнце */}
      <circle cx="330" cy="62" r="34" fill="#ffc93c" opacity="0.85" />

      {/* земля */}
      <ellipse cx="200" cy="254" rx="192" ry="14" fill="#ffe48a" opacity="0.5" />

      {/* улей 1 */}
      <g>
        <rect x="52" y="196" width="88" height="54" rx="12" fill="#f5b301" />
        <rect x="60" y="152" width="72" height="44" rx="10" fill="#ffc93c" />
        <rect x="70" y="116" width="52" height="36" rx="9" fill="#ffe48a" />
        <rect x="86" y="222" width="20" height="14" rx="5" fill="#33230f" />
      </g>

      {/* улей 2 */}
      <g>
        <rect x="160" y="210" width="76" height="40" rx="10" fill="#d99a00" />
        <rect x="168" y="176" width="60" height="34" rx="9" fill="#f5b301" />
        <rect x="176" y="146" width="44" height="30" rx="8" fill="#ffc93c" />
        <rect x="186" y="228" width="18" height="12" rx="5" fill="#33230f" />
      </g>

      {/* улей 3 */}
      <g>
        <rect x="262" y="196" width="88" height="54" rx="12" fill="#f5b301" />
        <rect x="270" y="152" width="72" height="44" rx="10" fill="#ffc93c" />
        <rect x="280" y="116" width="52" height="36" rx="9" fill="#ffe48a" />
        <rect x="296" y="222" width="20" height="14" rx="5" fill="#33230f" />
      </g>

      {/* пчела */}
      <g>
        <ellipse cx="126" cy="84" rx="12" ry="9" fill="#33230f" />
        <path d="M119 79v10" stroke="#f5b301" strokeWidth="3" />
        <path d="M127 78v12" stroke="#f5b301" strokeWidth="3" />
        <ellipse cx="116" cy="70" rx="9" ry="5.5" fill="#ffffff" opacity="0.85" transform="rotate(-24 116 70)" />
      </g>
    </svg>
  );
}
