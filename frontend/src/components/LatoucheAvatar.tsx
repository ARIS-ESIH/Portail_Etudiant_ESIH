import { useId } from "react";

/**
 * Avatar de M. Latouche, l'assistant du Portail Étudiant ESIH :
 * personnage à lunettes, maillot blanc ajusté, logo officiel ESIH (spirale rouge,
 * tiré de esih.edu) sur le côté gauche de la poitrine.
 */
export function LatoucheAvatar({ size = 32, title }: { size?: number; title?: string }) {
  const uid = useId().replace(/:/g, "");
  const id = (name: string) => `${name}-${uid}`;
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 128 128"
      xmlns="http://www.w3.org/2000/svg"
      role={title ? "img" : undefined}
      aria-hidden={title ? undefined : true}
      aria-label={title}
      className="latouche-avatar"
    >
      <defs>
        <clipPath id={id("clip")}>
          <circle cx="64" cy="64" r="64" />
        </clipPath>
        <radialGradient id={id("bg")} cx="50%" cy="35%" r="75%">
          <stop offset="0%" stopColor="#2A5566" />
          <stop offset="100%" stopColor="#102A33" />
        </radialGradient>
        <radialGradient id={id("skin")} cx="42%" cy="38%" r="70%">
          <stop offset="0%" stopColor="#A26B47" />
          <stop offset="60%" stopColor="#8A5636" />
          <stop offset="100%" stopColor="#6B3F25" />
        </radialGradient>
        <linearGradient id={id("neck")} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#5E361F" />
          <stop offset="100%" stopColor="#7C4B2E" />
        </linearGradient>
        <linearGradient id={id("shirt")} x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor="#D9DEE2" />
          <stop offset="22%" stopColor="#FFFFFF" />
          <stop offset="78%" stopColor="#FFFFFF" />
          <stop offset="100%" stopColor="#D3D9DE" />
        </linearGradient>
        <linearGradient id={id("hair")} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#2B211D" />
          <stop offset="100%" stopColor="#120D0B" />
        </linearGradient>
      </defs>

      <g clipPath={`url(#${id("clip")})`}>
        <rect width="128" height="128" fill={`url(#${id("bg")})`} />

        {/* Cou */}
        <path d="M54 74h20v22c0 4-4.5 7-10 7s-10-3-10-7z" fill={`url(#${id("neck")})`} />

        {/* Maillot blanc ajusté */}
        <path
          d="M14 132c0-24 15-36 32-39.5 4 6 10 9.5 18 9.5s14-3.5 18-9.5c17 3.5 32 15.5 32 39.5z"
          fill={`url(#${id("shirt")})`}
        />
        {/* Plis et coutures (coupe près du corps) */}
        <path d="M33 99c3 9 4 20 4 33" fill="none" stroke="#C9D0D6" strokeWidth="1.4" />
        <path d="M95 99c-3 9-4 20-4 33" fill="none" stroke="#C9D0D6" strokeWidth="1.4" />
        <path d="M52 112c4 2 8 2.6 12 2.6" fill="none" stroke="#E3E7EA" strokeWidth="1.2" />
        {/* Col rond bordé de rouge */}
        <path d="M46 92.5c4 6.5 10 10 18 10s14-3.5 18-10" fill="none" stroke="#A41E37" strokeWidth="3" />

        {/* Logo officiel ESIH (spirale) : côté gauche de la poitrine */}
        <svg x="71" y="101" width="22" height="15" viewBox="0 12 292 196" preserveAspectRatio="xMidYMid meet">
          <image href="/images/esih-logo-officiel.png" x="0" y="0" width="750" height="215" />
        </svg>

        {/* Oreilles */}
        <ellipse cx="40.5" cy="60" rx="5" ry="6.5" fill="#7C4B2E" />
        <ellipse cx="87.5" cy="60" rx="5" ry="6.5" fill="#7C4B2E" />

        {/* Visage */}
        <path
          d="M42 56c0-15 9.5-25 22-25s22 10 22 25c0 15-8 29-22 29S42 71 42 56z"
          fill={`url(#${id("skin")})`}
        />
        {/* Ombre de la mâchoire */}
        <path d="M46 68c3 9 9.5 16 18 16s15-7 18-16c-4 6-10 9.5-18 9.5S50 74 46 68z" fill="#6B3F25" opacity="0.35" />

        {/* Cheveux courts */}
        <path
          d="M41.5 55c-1.5-17 8-27.5 22.5-27.5S88 38 86.5 55c-1.6-6.5-4.5-11-8-13.2-4 2.4-9 3.4-14.5 3.4s-10.5-1-14.5-3.4c-3.5 2.2-6.4 6.7-8 13.2z"
          fill={`url(#${id("hair")})`}
        />
        <path d="M50 38c4 2.4 8.6 3.4 14 3.4S74 40.4 78 38" fill="none" stroke="#3A2C26" strokeWidth="0.8" opacity="0.6" />

        {/* Sourcils */}
        <path d="M48.5 50.5q5.5-3 11 -0.6" fill="none" stroke="#1A1210" strokeWidth="2" strokeLinecap="round" />
        <path d="M68.5 49.9q5.5-2.4 11 0.6" fill="none" stroke="#1A1210" strokeWidth="2" strokeLinecap="round" />

        {/* Yeux */}
        <ellipse cx="54.5" cy="58" rx="3.2" ry="2.4" fill="#FFFFFF" />
        <ellipse cx="73.5" cy="58" rx="3.2" ry="2.4" fill="#FFFFFF" />
        <circle cx="54.8" cy="58.2" r="1.9" fill="#2A1A12" />
        <circle cx="73.8" cy="58.2" r="1.9" fill="#2A1A12" />
        <circle cx="55.4" cy="57.5" r="0.6" fill="#FFFFFF" />
        <circle cx="74.4" cy="57.5" r="0.6" fill="#FFFFFF" />

        {/* Lunettes */}
        <g fill="rgba(210,230,240,0.18)" stroke="#151515" strokeWidth="2.2">
          <rect x="45.5" y="51.5" width="17" height="13" rx="5" />
          <rect x="65.5" y="51.5" width="17" height="13" rx="5" />
        </g>
        <path d="M62.5 56.5q1.5-1.6 3 0" fill="none" stroke="#151515" strokeWidth="2" />
        <path d="M45.5 56l-4.6-1.6M82.5 56l4.6-1.6" stroke="#151515" strokeWidth="2" strokeLinecap="round" />
        <path d="M48 53.5l4 0" stroke="#FFFFFF" strokeWidth="1" opacity="0.55" strokeLinecap="round" />
        <path d="M68 53.5l4 0" stroke="#FFFFFF" strokeWidth="1" opacity="0.55" strokeLinecap="round" />

        {/* Nez */}
        <path d="M62 63.5c-1.5 2.6-1.3 4.6 2 4.6s3.5-2 2-4.6" fill="none" stroke="#5E361F" strokeWidth="1.5" strokeLinecap="round" />

        {/* Sourire */}
        <path d="M56 72.5q8 6 16 0" fill="none" stroke="#3E1F12" strokeWidth="2.2" strokeLinecap="round" />
        <path d="M58.5 73.6q5.5 3.2 11 0" fill="#FFFFFF" opacity="0.85" />
      </g>
    </svg>
  );
}
