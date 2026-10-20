import * as Dialog from '@radix-ui/react-dialog';
import type { ReactNode } from 'react';
import { MaterialIcon } from './MaterialIcon';
import { cn } from '@/lib/utils';

export function LModal({
  open,
  onOpenChange,
  title,
  subtitle,
  children,
  footer,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  subtitle?: string;
  children: ReactNode;
  footer?: ReactNode;
}) {
  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/60" />
        <Dialog.Content
          aria-describedby={undefined}
          className="fixed left-1/2 top-1/2 z-50 flex max-h-[90vh] w-[calc(100vw-2rem)] max-w-lg -translate-x-1/2 -translate-y-1/2 flex-col gap-4 overflow-y-auto border-2 border-black bg-white p-6 shadow-brutal-xl"
        >
          <div className="flex items-start justify-between border-b-2 border-black pb-3">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center border-2 border-black bg-[#ffcc00] shadow-brutal-sm">
                <MaterialIcon name="add_link" className="text-[20px] font-bold text-black" />
              </div>
              <div>
                <Dialog.Title className="font-headline text-lg font-extrabold tracking-tight text-black">
                  {title}
                </Dialog.Title>
                {subtitle && <p className="font-mono text-xs text-[#555]">{subtitle}</p>}
              </div>
            </div>
            <Dialog.Close
              aria-label="Close"
              className={cn(
                'border-2 border-black p-1 shadow-brutal-sm transition-all',
                'hover:bg-black/10 active:translate-x-[1px] active:translate-y-[1px] active:shadow-none'
              )}
            >
              <MaterialIcon name="close" className="text-[18px]" />
            </Dialog.Close>
          </div>
          <div>{children}</div>
          {footer && (
            <div className="flex items-center justify-end gap-3 border-t-2 border-black pt-4">{footer}</div>
          )}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
