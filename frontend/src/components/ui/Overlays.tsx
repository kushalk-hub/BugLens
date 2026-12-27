import type { ReactNode } from 'react';
import * as Dialog from '@radix-ui/react-dialog';
import * as DropdownMenu from '@radix-ui/react-dropdown-menu';
import * as RadixTooltip from '@radix-ui/react-tooltip';
import * as RadixTabs from '@radix-ui/react-tabs';
import { MaterialIcon } from '@/components/light/MaterialIcon';
import { Button } from './Button';
import { cn } from '@/lib/utils';

export function TooltipProvider({ children }: { children: ReactNode }) {
  return (
    <RadixTooltip.Provider delayDuration={250} skipDelayDuration={100}>
      {children}
    </RadixTooltip.Provider>
  );
}

export function Tooltip({ content, children }: { content: ReactNode; children: ReactNode }) {
  return (
    <RadixTooltip.Root>
      <RadixTooltip.Trigger asChild>{children}</RadixTooltip.Trigger>
      <RadixTooltip.Portal>
        <RadixTooltip.Content
          sideOffset={6}
          className="z-50 border-2 border-black bg-white px-2.5 py-1.5 font-headline text-xs font-bold text-ink shadow-brutal-sm animate-fade-in"
        >
          {content}
          <RadixTooltip.Arrow className="fill-black" />
        </RadixTooltip.Content>
      </RadixTooltip.Portal>
    </RadixTooltip.Root>
  );
}

export function Modal({
  open,
  onOpenChange,
  title,
  description,
  children,
  footer,
  className,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description?: string;
  children: ReactNode;
  footer?: ReactNode;
  className?: string;
}) {
  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-black/45 animate-fade-in" />
        <Dialog.Content
          className={cn(
            'fixed left-1/2 top-1/2 z-50 max-h-[90vh] w-[calc(100%-2rem)] max-w-lg -translate-x-1/2 -translate-y-1/2 overflow-y-auto border-2 border-black bg-white shadow-brutal-lg animate-fade-in',
            className
          )}
        >
          <div className="flex items-start justify-between gap-3 border-b-2 border-black bg-bg-base px-5 py-3.5">
            <div className="min-w-0">
              <Dialog.Title className="font-headline text-base font-extrabold text-ink">{title}</Dialog.Title>
              {description && (
                <Dialog.Description className="mt-1 text-xs text-ink-muted">{description}</Dialog.Description>
              )}
            </div>
            <Dialog.Close asChild>
              <Button variant="ghost" size="xs" aria-label="Close dialog">
                <MaterialIcon name="close" className="text-lg" />
              </Button>
            </Dialog.Close>
          </div>
          <div className="px-5 py-4">{children}</div>
          {footer && <div className="flex flex-wrap items-center justify-end gap-2 border-t border-border-subtle bg-bg-elevated/40 px-5 py-3">{footer}</div>}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

export function ConfirmDialog({
  open,
  onOpenChange,
  title,
  description,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  variant = 'primary',
  loading = false,
  onConfirm,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description: ReactNode;
  confirmLabel?: string;
  cancelLabel?: string;
  variant?: 'primary' | 'danger' | 'success';
  loading?: boolean;
  onConfirm: () => void;
}) {
  return (
    <Modal
      open={open}
      onOpenChange={onOpenChange}
      title={title}
      footer={
        <>
          <Button variant="secondary" onClick={() => onOpenChange(false)} disabled={loading}>
            {cancelLabel}
          </Button>
          <Button variant={variant} onClick={onConfirm} loading={loading}>
            {confirmLabel}
          </Button>
        </>
      }
    >
      <div className="text-sm text-ink-secondary">{description}</div>
    </Modal>
  );
}

export function Dropdown({
  trigger,
  items,
  align = 'end',
}: {
  trigger: ReactNode;
  items: Array<{ label: string; onSelect: () => void; disabled?: boolean; danger?: boolean }>;
  align?: 'start' | 'center' | 'end';
}) {
  return (
    <DropdownMenu.Root>
      <DropdownMenu.Trigger asChild>{trigger}</DropdownMenu.Trigger>
      <DropdownMenu.Portal>
        <DropdownMenu.Content
          align={align}
          sideOffset={6}
          className="z-50 min-w-[180px] border-2 border-black bg-white p-1 shadow-brutal animate-fade-in"
        >
          {items.map((item) => (
            <DropdownMenu.Item
              key={item.label}
              disabled={item.disabled}
              onSelect={item.onSelect}
              className={cn(
                'cursor-pointer px-2.5 py-1.5 font-headline text-xs font-semibold outline-none data-[highlighted]:bg-accent-yellow-soft',
                item.danger && 'text-accent-red'
              )}
            >
              {item.label}
            </DropdownMenu.Item>
          ))}
        </DropdownMenu.Content>
      </DropdownMenu.Portal>
    </DropdownMenu.Root>
  );
}

export const Tabs = RadixTabs.Root;
export const TabsList = ({ className, children }: { className?: string; children: ReactNode }) => (
  <RadixTabs.List className={cn('inline-flex flex-wrap gap-1 border-b-2 border-black', className)}>{children}</RadixTabs.List>
);
export const TabsTrigger = ({ className, children, value }: { className?: string; children: ReactNode; value: string }) => (
  <RadixTabs.Trigger
    value={value}
    className={cn(
      'border-2 border-transparent px-3 py-1.5 font-headline text-xs font-bold text-ink-muted transition-colors hover:text-ink data-[state=active]:border-black data-[state=active]:bg-accent-yellow data-[state=active]:text-ink',
      className
    )}
  >
    {children}
  </RadixTabs.Trigger>
);
export const TabsContent = ({ className, children, value }: { className?: string; children: ReactNode; value: string }) => (
  <RadixTabs.Content value={value} className={cn('pt-4 animate-fade-in', className)}>{children}</RadixTabs.Content>
);
