import { cn } from '@/lib/utils';

export interface MaterialIconProps {
  name: string;
  className?: string;
  filled?: boolean;
}

/**
 * Light-system icon primitive. Renders the Google Material Symbols ligature
 * name inside a fixed inline box so icon columns stay aligned. The font is
 * loaded in index.html; tests only assert the ligature text and class hook.
 */
export function MaterialIcon({ name, className, filled = false }: MaterialIconProps) {
  return (
    <span
      aria-hidden="true"
      className={cn(
        'material-symbols-outlined inline-flex select-none items-center justify-center leading-none',
        className
      )}
      style={filled ? { fontVariationSettings: "'FILL' 1" } : undefined}
    >
      {name}
    </span>
  );
}
