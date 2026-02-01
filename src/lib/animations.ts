import type { Variants, Transition } from "framer-motion";

export const smoothEasing = [0.19, 1, 0.22, 1] as const;

export const defaultTransition: Transition = {
  duration: 0.7,
  ease: smoothEasing as unknown as number[],
};

// --- Entrance Variants ---

export const fadeUp: Variants = {
  hidden: { opacity: 0, y: 30 },
  visible: {
    opacity: 1,
    y: 0,
    transition: defaultTransition,
  },
};

export const fadeInLeft: Variants = {
  hidden: { opacity: 0, x: -40 },
  visible: {
    opacity: 1,
    x: 0,
    transition: defaultTransition,
  },
};

export const fadeInRight: Variants = {
  hidden: { opacity: 0, x: 40 },
  visible: {
    opacity: 1,
    x: 0,
    transition: defaultTransition,
  },
};

export const scaleIn: Variants = {
  hidden: { opacity: 0, scale: 0.9 },
  visible: {
    opacity: 1,
    scale: 1,
    transition: { duration: 0.8, ease: smoothEasing as unknown as number[] },
  },
};

export const slideDown: Variants = {
  hidden: { opacity: 0, y: -20 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.5, ease: smoothEasing as unknown as number[] },
  },
};

// --- Stagger Containers ---

export const staggerContainer: Variants = {
  hidden: {},
  visible: {
    transition: {
      staggerChildren: 0.1,
      delayChildren: 0.1,
    },
  },
};

export const staggerContainerSlow: Variants = {
  hidden: {},
  visible: {
    transition: {
      staggerChildren: 0.15,
      delayChildren: 0.2,
    },
  },
};

export const staggerContainerFast: Variants = {
  hidden: {},
  visible: {
    transition: {
      staggerChildren: 0.08,
      delayChildren: 0.05,
    },
  },
};

// --- Hover / Tap Interactions ---

export const cardHover = {
  y: -8,
  transition: { duration: 0.3, ease: "easeOut" as const },
};

export const cardHoverSubtle = {
  y: -4,
  boxShadow: "0 8px 30px rgba(0, 0, 0, 0.08)",
  transition: { duration: 0.3, ease: "easeOut" as const },
};

export const buttonHover = {
  scale: 1.03,
  transition: { duration: 0.2 },
};

export const buttonTap = {
  scale: 0.97,
};

// --- Float animation for badges ---

export const floatAnimation = {
  y: [0, -8, 0],
  transition: {
    duration: 3,
    repeat: Infinity,
    ease: "easeInOut" as const,
  },
};

export const floatAnimationSlow = {
  y: [0, -6, 0],
  transition: {
    duration: 4,
    repeat: Infinity,
    ease: "easeInOut" as const,
  },
};

export const floatAnimationOffset = {
  y: [0, -10, 0],
  transition: {
    duration: 3.5,
    repeat: Infinity,
    ease: "easeInOut" as const,
    delay: 0.5,
  },
};
