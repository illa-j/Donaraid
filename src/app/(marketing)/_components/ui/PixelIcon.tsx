import type { CSSProperties } from 'react';
import { ICON_DEFAULTS, getIconPaths, type IconName } from './pixel-icons';

type PixelIconProps = {
  name: IconName;
  /** Rendered width in px; height follows the icon's aspect ratio. */
  size?: number;
  className?: string;
  style?: CSSProperties;
  /** Override individual palette characters, e.g. { k: "currentColor" }. */
  palette?: Partial<Record<string, string>>;
  title?: string;
};

export function PixelIcon({
  name,
  size = 24,
  className,
  style,
  palette,
  title,
}: PixelIconProps) {
  const def = ICON_DEFAULTS[name];
  const paths = getIconPaths(name, palette);
  const height = Math.max(1, Math.round((size * def.height) / def.width));

  return (
    <svg
      viewBox={`0 0 ${def.width} ${def.height}`}
      width={size}
      height={height}
      shapeRendering="crispEdges"
      className={className}
      style={style}
      role={title ? 'img' : undefined}
      aria-hidden={title ? undefined : true}
      aria-label={title}
      focusable="false"
    >
      {title ? <title>{title}</title> : null}
      {paths.map((path) => (
        <path key={path.fill} d={path.d} fill={path.fill} />
      ))}
    </svg>
  );
}
