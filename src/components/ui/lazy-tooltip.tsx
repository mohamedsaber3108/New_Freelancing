import {
  Suspense,
  cloneElement,
  lazy,
  useState,
  type FocusEvent,
  type PointerEvent,
  type ReactElement,
  type ReactNode,
} from "react";

/**
 * A tooltip that loads the Radix tooltip (and its positioning code) on the first hover or focus
 * of its trigger, so pages that only show the trigger do not download it (spec 14 task 7). Until
 * then the trigger renders as it is. After loading it behaves like the plain Tooltip and opens at
 * once if the pointer or focus is still on the trigger.
 *
 * `children` is one element that accepts pointer and focus handlers (a DOM element or a component
 * that spreads its props onto one).
 */
const TooltipImpl = lazy(() =>
  import("./lazy-tooltip-impl").then((mod) => ({ default: mod.TooltipImpl })),
);

type TriggerProps = {
  onPointerEnter?: (event: PointerEvent<HTMLElement>) => void;
  onPointerLeave?: (event: PointerEvent<HTMLElement>) => void;
  onFocus?: (event: FocusEvent<HTMLElement>) => void;
  onBlur?: (event: FocusEvent<HTMLElement>) => void;
};

export function LazyTooltip({
  content,
  children,
}: {
  content: ReactNode;
  children: ReactElement<TriggerProps>;
}) {
  const [loaded, setLoaded] = useState(false);
  const [active, setActive] = useState(false);

  if (!loaded) {
    const props = children.props;
    return cloneElement(children, {
      onPointerEnter: (event: PointerEvent<HTMLElement>) => {
        props.onPointerEnter?.(event);
        setActive(true);
        setLoaded(true);
      },
      onPointerLeave: (event: PointerEvent<HTMLElement>) => {
        props.onPointerLeave?.(event);
        setActive(false);
      },
      onFocus: (event: FocusEvent<HTMLElement>) => {
        props.onFocus?.(event);
        setActive(true);
        setLoaded(true);
      },
      onBlur: (event: FocusEvent<HTMLElement>) => {
        props.onBlur?.(event);
        setActive(false);
      },
    });
  }
  return (
    <Suspense fallback={children}>
      <TooltipImpl content={content} defaultOpen={active}>
        {children}
      </TooltipImpl>
    </Suspense>
  );
}
