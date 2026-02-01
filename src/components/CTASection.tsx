import { useRef } from "react";
import { motion, useInView } from "framer-motion";
import { ArrowRight } from "lucide-react";
import { fadeUp, staggerContainerSlow, buttonHover, buttonTap } from "@/lib/animations";

interface CTASectionProps {
  onGetStarted: () => void;
}

const CTASection = ({ onGetStarted }: CTASectionProps) => {
  const sectionRef = useRef<HTMLElement>(null);
  const isInView = useInView(sectionRef, { once: true, margin: "-100px" });

  return (
    <section
      ref={sectionRef}
      className="py-20 md:py-32 bg-gradient-to-br from-[#FFECD2] via-[#FCB69F]/40 to-[#FFF3ED]"
    >
      <motion.div
        initial="hidden"
        animate={isInView ? "visible" : "hidden"}
        variants={staggerContainerSlow}
        className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center"
      >
        <motion.h2
          variants={fadeUp}
          className="font-display font-bold text-3xl sm:text-4xl md:text-5xl lg:text-6xl tracking-tight text-[#1C1917]"
        >
          Start learning anything
          <br className="hidden sm:block" /> in 30 seconds
        </motion.h2>
        <motion.p
          variants={fadeUp}
          className="text-lg sm:text-xl text-[#78716C] mt-6 max-w-2xl mx-auto"
        >
          Join thousands of learners who are mastering new skills every day with
          AI-powered micro-lessons.
        </motion.p>
        <motion.div variants={fadeUp} className="mt-10">
          <motion.button
            whileHover={buttonHover}
            whileTap={buttonTap}
            onClick={onGetStarted}
            className="inline-flex items-center justify-center px-10 py-4 rounded-full bg-[#FE5C02] text-white font-semibold text-lg shadow-lg shadow-orange-500/25 hover:shadow-xl hover:shadow-orange-500/30 hover:bg-[#E54D00] transition-all"
          >
            Get Started — It's Free
            <ArrowRight className="ml-2 w-5 h-5" />
          </motion.button>
        </motion.div>
      </motion.div>
    </section>
  );
};

export default CTASection;
