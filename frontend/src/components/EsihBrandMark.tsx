export function EsihBrandMark({ size = 40 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 44 44"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
      className="esih-crest"
    >
      <rect x="1.5" y="1.5" width="41" height="41" rx="9" fill="#0F252E" stroke="#A41E37" strokeWidth="2.2" />
      <path d="M9 12.5H35V16H13V20.5H31V24H13V28.5H35V32H9V12.5Z" fill="#FFFFFF" fillOpacity="0.16" />
      <rect x="6" y="34.5" width="32" height="3.2" rx="1.6" fill="#A41E37" />
      <text
        x="22"
        y="25.5"
        textAnchor="middle"
        fill="#FFFFFF"
        fontFamily="Montserrat, system-ui, sans-serif"
        fontWeight="800"
        fontSize="13.5"
        letterSpacing="0.06em"
      >
        ESIH
      </text>
    </svg>
  );
}

