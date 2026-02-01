import { useRef } from "react";
import { motion, useInView } from "framer-motion";
import { Search, Sparkles, Zap } from "lucide-react";
import { fadeUp, staggerContainerSlow } from "@/lib/animations";

const steps = [
  {
    number: "01",
    icon: <Search className="w-6 h-6" />,
    title: "Type any topic",
    description:
      "Enter any subject you want to learn — from quantum physics to guitar chords. Our AI understands it all.",
  },
  {
    number: "02",
    icon: <Sparkles className="w-6 h-6" />,
    title: "AI generates your lesson",
    description:
      "Our AI crafts a personalized micro-lesson tailored to your learning style, age, and preferred tone.",
  },
  {
    number: "03",
    icon: <Zap className="w-6 h-6" />,
    title: "Learn in 30 seconds",
    description:
      "Absorb the key concepts in a concise, engaging format designed for maximum retention and understanding.",
  },
];

const HowItWorks = () => {
  const sectionRef = useRef<HTMLElement>(null);
  const isInView = useInView(sectionRef, { once: true, margin: "-100px" });

  return (
    <section
      ref={sectionRef}
      className="py-20 md:py-32 bg-[#F8F7F4]"
      id="how-it-works"
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <motion.div
          initial="hidden"
          animate={isInView ? "visible" : "hidden"}
          variants={staggerContainerSlow}
          className="text-center mb-16"
        >
          <motion.div
            variants={fadeUp}
            className="inline-flex items-center px-4 py-1.5 rounded-full text-sm font-medium bg-[#FFF3ED] text-[#FE5C02] mb-4"
          >
            How It Works
          </motion.div>
          <motion.h2
            variants={fadeUp}
            className="font-display font-bold text-3xl sm:text-4xl md:text-5xl tracking-tight text-[#1C1917]"
          >
            Three steps to start learning
          </motion.h2>
          <motion.p
            variants={fadeUp}
            className="text-lg text-[#78716C] max-w-2xl mx-auto mt-4"
          >
            No setup, no courses to buy, no lengthy sign-ups. Just type and
            learn.
          </motion.p>
        </motion.div>

        <motion.div
          initial="hidden"
          animate={isInView ? "visible" : "hidden"}
          variants={staggerContainerSlow}
          className="relative grid grid-cols-1 md:grid-cols-3 gap-8 md:gap-6"
        >
          {/* Connecting line (desktop only) */}
          <div className="hidden md:block absolute top-24 left-[20%] right-[20%] h-px border-t-2 border-dashed border-[#E7E5E4] z-0" />

          {steps.map((step) => (
            <motion.div
              key={step.number}
              variants={fadeUp}
              className="relative z-10 flex flex-col items-center text-center"
            >
              <div className="w-12 h-12 rounded-full bg-[#FE5C02] text-white flex items-center justify-center text-sm font-bold mb-6">
                {step.number}
              </div>
              <div className="bg-white border border-[#E7E5E4] rounded-2xl p-8 w-full shadow-sm">
                <div className="w-12 h-12 rounded-xl bg-[#FFF3ED] text-[#FE5C02] flex items-center justify-center mx-auto mb-4">
                  {step.icon}
                </div>
                <h3 className="text-xl font-semibold text-[#1C1917] mb-3">
                  {step.title}
                </h3>
                <p className="text-[#78716C] leading-relaxed">
                  {step.description}
                </p>
              </div>
            </motion.div>
          ))}
        </motion.div>
      </div>
    </section>
  );
};

export default HowItWorks;
