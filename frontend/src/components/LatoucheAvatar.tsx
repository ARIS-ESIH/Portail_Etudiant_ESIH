/** Avatar de M. Latouche, l'assistant du Portail Étudiant ESIH (portrait recadré, WebP 128/256 px). */
export function LatoucheAvatar({ size = 32, title }: { size?: number; title?: string }) {
  const base = size > 64 ? "/images/latouche-256.webp" : "/images/latouche-128.webp";
  return (
    <img
      src={base}
      srcSet={size > 64 ? undefined : "/images/latouche-128.webp 1x, /images/latouche-256.webp 2x"}
      width={size}
      height={size}
      alt={title ?? ""}
      aria-hidden={title ? undefined : true}
      className="latouche-avatar"
      decoding="async"
      draggable={false}
    />
  );
}
