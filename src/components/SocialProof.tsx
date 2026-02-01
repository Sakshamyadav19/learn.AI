import { useRef, useEffect, useState } from "react";
import { motion, useInView } from "framer-motion";
import { fadeUp, staggerContainerFast } from "@/lib/animations";

interface StatCounterProps {
  end: number;
  suffix: string;
  label: string;
  inView: boolean;
}

const StatCounter = ({ end, suffix, label, inView }: StatCounterProps) => {
  const [count, setCount] = useState(0);

  useEffect(() => {
    if (!inView) return;
    let start = 0;
    const duration = 2000;
    const increment = end / (duration / 16);
    const timer = setInterval(() => {
      start += increment;
      if (start >= end) {
        setCount(end);
        clearInterval(timer);
      } else {
        setCount(Math.floor(start));
      }
    }, 16);
    return () => clearInterval(timer);
  }, [inView, end]);

  return (
    <motion.div variants={fadeUp} className="text-center px-6 py-4">
      <p className="text-3xl sm:text-4xl font-display font-bold text-[#1C1917]">
        {count.toLocaleString()}
        {suffix}
      </p>
      <p className="text-sm text-[#78716C] mt-1">{label}</p>
    </motion.div>
  );
};

const SocialProof = () => {
  const sectionRef = useRef<HTMLElement>(null);
  const isInView = useInView(sectionRef, { once: true, margin: "-50px" });

  const stats = [
    { end: 10000, suffix: "+", label: "Learners" },
    { end: 50000, suffix: "+", label: "Lessons Generated" },
    { end: 30, suffix: "s", label: "Average Lesson" },
    { end: 4.9, suffix: "/5", label: "User Rating" },
  ];

  return (
    <section ref={sectionRef} className="bg-[#F0EDE8] py-12 md:py-16">
      <motion.div
        initial="hidden"
        animate={isInView ? "visible" : "hidden"}
        variants={staggerContainerFast}
        className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-2 md:grid-cols-4 gap-4"
      >
        {stats.map((stat) => (
          <StatCounter
            key={stat.label}
            end={stat.end}
            suffix={stat.suffix}
            label={stat.label}
            inView={isInView}
          />
        ))}
      </motion.div>
    </section>
  );
};

export default SocialProof;
