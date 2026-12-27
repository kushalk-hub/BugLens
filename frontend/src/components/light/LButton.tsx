import { forwardRef } from 'react';
import { Button, type ButtonProps, type ButtonVariant } from '@/components/ui/Button';

export type LButtonVariant = 'yellow' | 'white' | 'black' | 'red' | 'ghost';

const variantMap: Record<LButtonVariant, ButtonVariant> = {
  yellow: 'primary',
  white: 'secondary',
  black: 'dark',
  red: 'danger',
  ghost: 'ghost',
};

export interface LButtonProps extends Omit<ButtonProps, 'variant'> {
  variant?: LButtonVariant;
}

export const LButton = forwardRef<HTMLButtonElement, LButtonProps>(
  ({ variant = 'white', ...props }, ref) => (
    <Button ref={ref} variant={variantMap[variant]} {...props} />
  )
);
LButton.displayName = 'LButton';
