import { useId } from "react";

/**
 * Avatar de M. Latouche, l'assistant du Portail Étudiant ESIH :
 * petit personnage à lunettes, maillot ajusté bordeaux avec l'écusson ESIH
 * sur le côté gauche de la poitrine (côté cœur).
 */
export function LatoucheAvatar({ size = 32, title }: { size?: number; title?: string }) {
  const clipId = useId();
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      xmlns="http://www.w3.org/2000/svg"
      role={title ? "img" : undefined}
      aria-hidden={title ? undefined : true}
      aria-label={title}
      className="latouche-avatar"
    >
      <defs>
        <clipPath id={clipId}>
          <circle cx="32" cy="32" r="32" />
        </clipPath>
      </defs>
      <g clipPath={`url(#${clipId})`}>
        {/* Fond */}
        <rect width="64" height="64" fill="#163541" />
        <circle cx="32" cy="30" r="24" fill="#1E4757" />

        {/* Cou */}
        <rect x="27.5" y="38" width="9" height="15" rx="3" fill="#7A4A2E" />

        {/* Maillot ajusté */}
        <path d="M8 66C8 53 17 46.5 26 45.5L32 52.5L38 45.5C47 46.5 56 53 56 66Z" fill="#A41E37" />
        {/* Manches et coutures latérales (coupe près du corps) */}
        <path d="M8 66C8 57 11 51 16 48.5L19 66Z" fill="#81182B" />
        <path d="M56 66C56 57 53 51 48 48.5L45 66Z" fill="#81182B" />
        {/* Col en V */}
        <path d="M26 45.5L32 52.5L38 45.5" fill="none" stroke="#FFFFFF" strokeWidth="2.2" strokeLinejoin="round" />

        {/* Écusson ESIH : côté gauche de la poitrine */}
        <g transform="translate(36.2 51.2) scale(0.88)">
          <rect width="10" height="7.5" rx="1.6" fill="#0F252E" stroke="#FFFFFF" strokeWidth="0.7" />
          <rect x="1.4" y="5.6" width="7.2" height="0.9" rx="0.45" fill="#F0523D" />
          <text
            x="5"
            y="4.6"
            textAnchor="middle"
            fill="#FFFFFF"
            fontFamily="Montserrat, system-ui, sans-serif"
            fontWeight="800"
            fontSize="3.6"
          >
            ESIH
          </text>
        </g>

        {/* Oreilles */}
        <circle cx="20.6" cy="30.5" r="2.6" fill="#7A4A2E" />
        <circle cx="43.4" cy="30.5" r="2.6" fill="#7A4A2E" />

        {/* Tête */}
        <ellipse cx="32" cy="29.5" rx="11.2" ry="12.2" fill="#8B5A3C" />

        {/* Cheveux courts */}
        <path
          d="M20.8 28C20.2 19 25.5 15 32 15C38.8 15 44 19 43.2 28C41.6 23.6 37.6 21.4 32 21.4C26.4 21.4 22.4 23.6 20.8 28Z"
          fill="#1A1412"
        />

        {/* Lunettes */}
        <g fill="rgba(255,255,255,0.22)" stroke="#111111" strokeWidth="1.6">
          <circle cx="27.2" cy="30" r="4.1" />
          <circle cx="36.8" cy="30" r="4.1" />
        </g>
        <path d="M31.3 29.6Q32 28.9 32.7 29.6" fill="none" stroke="#111111" strokeWidth="1.4" />
        <path d="M23.1 29.4L21.4 28.6M40.9 29.4L42.6 28.6" stroke="#111111" strokeWidth="1.3" strokeLinecap="round" />

        {/* Yeux */}
        <circle cx="27.4" cy="30.4" r="1.15" fill="#1A1412" />
        <circle cx="36.6" cy="30.4" r="1.15" fill="#1A1412" />

        {/* Sourire */}
        <path d="M28.4 36Q32 38.9 35.6 36" fill="none" stroke="#3A1F12" strokeWidth="1.5" strokeLinecap="round" />
      </g>
    </svg>
  );
}
