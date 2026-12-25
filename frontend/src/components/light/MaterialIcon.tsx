import { cn } from '@/lib/utils';

/**
 * Material Symbols Outlined icon with offline-safe rendering.
 * If the webfont fails to load, the ligature text stays inside a fixed-size
 * box so layout never breaks; the box is decorative (aria-hidden).
 */
export function MaterialIcon({ name, className }: { name: string; className?: string }) {
  return (
    <span
      aria-hidden
      className={cn(
        'material-symbols-outlined inline-flex h-[18px] w-[18px] shrink-0 select-none items-center justify-center overflow-hidden text-[18px] leading-none',
        className
      )}
    >
      {name}
    </span>
  );
}
