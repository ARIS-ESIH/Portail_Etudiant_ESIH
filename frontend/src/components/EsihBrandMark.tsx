/**
 * Logo officiel de l'ESIH (fond retiré, couleurs d'origine de esih.edu),
 * posé sur une plaque blanche pour rester fidèle et lisible sur les fonds bleu nuit.
 */
export function EsihBrandMark({ height = 34, alt = "" }: { height?: number; alt?: string }) {
  return (
    <span className="esih-logo-plate">
      <img
        src="/images/esih-logo.png"
        alt={alt}
        width={Math.round((height * 500) / 144)}
        height={height}
        className="esih-logo-img"
        decoding="async"
      />
    </span>
  );
}
