import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { twMerge } from "tailwind-merge";
import { clsx } from "clsx";
const styles = cva(
  "inline-flex min-h-12 items-center justify-center gap-3 rounded-full px-6 text-sm font-bold transition-colors",
  {
    variants: {
      variant: {
        primary: "bg-ink text-white hover:bg-[#533321]",
        outline: "border border-orange-200 bg-white hover:bg-orange-50",
      },
    },
    defaultVariants: { variant: "primary" },
  },
);
export function Button({
  asChild = false,
  className,
  variant,
  ...props
}: React.ComponentProps<"button"> &
  VariantProps<typeof styles> & { asChild?: boolean }) {
  const Component = asChild ? Slot : "button";
  return (
    <Component
      className={twMerge(clsx(styles({ variant }), className))}
      {...props}
    />
  );
}
