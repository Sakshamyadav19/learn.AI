import { useRef } from "react";
import { motion, useInView } from "framer-motion";
import { fadeUp, staggerContainerSlow, cardHoverSubtle } from "@/lib/animations";
import adaptiveLearning from "@/assets/adaptive-learning.jpg";

const BentoFeatures = () => {
  const sectionRef = useRef<HTMLElement>(null);
  const isInView = useInView(sectionRef, { once: true, margin: "-100px" });

  return (
    <section
      ref={sectionRef}
      className="py-20 md:py-32 bg-[#F0EDE8]"
      id="features"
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
            Features
          </motion.div>
          <motion.h2
            variants={fadeUp}
            className="font-display font-bold text-3xl sm:text-4xl md:text-5xl tracking-tight text-[#1C1917]"
          >
            Built for the way you learn
          </motion.h2>
          <motion.p
            variants={fadeUp}
            className="text-lg text-[#78716C] max-w-2xl mx-auto mt-4"
          >
            Every feature designed to maximize your learning in minimum time.
          </motion.p>
        </motion.div>

        <motion.div
          initial="hidden"
          animate={isInView ? "visible" : "hidden"}
          variants={staggerContainerSlow}
          className="grid grid-cols-1 md:grid-cols-3 gap-4 md:gap-5"
        >
          {/* Large card - spans 2 cols */}
          <motion.div
            variants={fadeUp}
            whileHover={cardHoverSubtle}
            className="md:col-span-2 md:row-span-2 relative rounded-2xl overflow-hidden border border-[#E7E5E4] min-h-[320px] md:min-h-[400px] group cursor-default"
          >
            <img
              src={adaptiveLearning}
              alt="AI Personalization"
              className="absolute inset-0 w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/30 to-transparent" />
            <div className="relative z-10 h-full flex flex-col justify-end p-8">
              <div className="inline-flex items-center px-3 py-1 rounded-full text-xs font-medium bg-white/20 backdrop-blur-sm text-white w-fit mb-3">
                Core Feature
              </div>
              <h3 className="text-2xl sm:text-3xl font-display font-bold text-white mb-2">
                AI Personalization
              </h3>
              <p className="text-white/80 max-w-md leading-relaxed">
                Advanced algorithms analyze your learning patterns and customize
                every lesson to match your unique style and pace.
              </p>
            </div>
          </motion.div>

          {/* Medium card - 30s Lessons */}
          <motion.div
            variants={fadeUp}
            whileHover={cardHoverSubtle}
            className="bg-white border border-[#E7E5E4] rounded-2xl p-8 shadow-sm cursor-default"
          >
            <div className="w-12 h-12 rounded-xl bg-[#FFF3ED] flex items-center justify-center mb-4">
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="#FE5C02"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="w-6 h-6"
              >
                <circle cx="12" cy="12" r="10" />
                <polyline points="12 6 12 12 16 14" />
              </svg>
            </div>
            <h3 className="text-xl font-semibold text-[#1C1917] mb-2">
              30-Second Lessons
            </h3>
            <p className="text-[#78716C] leading-relaxed">
              Bite-sized micro-lessons designed to fit into any schedule. Learn
              during coffee breaks or commutes.
            </p>
          </motion.div>

          {/* Medium card - Progress Tracking */}
          <motion.div
            variants={fadeUp}
            whileHover={cardHoverSubtle}
            className="bg-white border border-[#E7E5E4] rounded-2xl p-8 shadow-sm cursor-default"
          >
            <div className="w-12 h-12 rounded-xl bg-[#FFF3ED] flex items-center justify-center mb-4">
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="#FE5C02"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="w-6 h-6"
              >
                <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z" />
                <polyline points="3.27 6.96 12 12.01 20.73 6.96" />
                <line x1="12" y1="22.08" x2="12" y2="12" />
              </svg>
            </div>
            <h3 className="text-xl font-semibold text-[#1C1917] mb-2">
              Progress Tracking
            </h3>
            <p className="text-[#78716C] leading-relaxed">
              Real-time analytics show your learning journey, retention rates,
              and skill mastery.
            </p>
          </motion.div>

          {/* Small card row - 3 across */}
          <motion.div
            variants={fadeUp}
            whileHover={cardHoverSubtle}
            className="bg-white border border-[#E7E5E4] rounded-2xl p-6 shadow-sm cursor-default"
          >
            <div className="w-10 h-10 rounded-lg bg-[#FFF3ED] flex items-center justify-center mb-3">
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="#FE5C02"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="w-5 h-5"
              >
                <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
                <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
              </svg>
            </div>
            <h3 className="text-lg font-semibold text-[#1C1917] mb-1">
              Multi-Topic Library
            </h3>
            <p className="text-sm text-[#78716C]">
              Thousands of subjects from languages to coding.
            </p>
          </motion.div>

          <motion.div
            variants={fadeUp}
            whileHover={cardHoverSubtle}
            className="bg-white border border-[#E7E5E4] rounded-2xl p-6 shadow-sm cursor-default"
          >
            <div className="w-10 h-10 rounded-lg bg-[#FFF3ED] flex items-center justify-center mb-3">
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="#FE5C02"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="w-5 h-5"
              >
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
              </svg>
            </div>
            <h3 className="text-lg font-semibold text-[#1C1917] mb-1">
              Spaced Repetition
            </h3>
            <p className="text-sm text-[#78716C]">
              Science-backed review for long-term retention.
            </p>
          </motion.div>

          <motion.div
            variants={fadeUp}
            whileHover={cardHoverSubtle}
            className="bg-white border border-[#E7E5E4] rounded-2xl p-6 shadow-sm cursor-default"
          >
            <div className="w-10 h-10 rounded-lg bg-[#FFF3ED] flex items-center justify-center mb-3">
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="#FE5C02"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="w-5 h-5"
              >
                <rect x="5" y="2" width="14" height="20" rx="2" ry="2" />
                <line x1="12" y1="18" x2="12.01" y2="18" />
              </svg>
            </div>
            <h3 className="text-lg font-semibold text-[#1C1917] mb-1">
              Any Device
            </h3>
            <p className="text-sm text-[#78716C]">
              Seamless sync across mobile, tablet, and desktop.
            </p>
          </motion.div>
        </motion.div>
      </div>
    </section>
  );
};

export default BentoFeatures;
