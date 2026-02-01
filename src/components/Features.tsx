import { useRef, type ReactNode } from "react";
import { motion, useInView } from "framer-motion";
import { fadeUp, staggerContainerSlow, cardHover } from "@/lib/animations";

interface FeatureCardProps {
  icon: ReactNode;
  title: string;
  description: string;
}

const FeatureCard = ({ icon, title, description }: FeatureCardProps) => (
  <motion.div
    variants={fadeUp}
    whileHover={cardHover}
    className="p-6 sm:p-8 rounded-2xl bg-white border border-gray-100 transition-colors hover:border-orange-200 hover:bg-gradient-to-br hover:from-white hover:to-orange-50"
  >
    <div className="rounded-full bg-orange-50 w-12 h-12 flex items-center justify-center text-[#FE5C02] mb-5">
      {icon}
    </div>
    <h3 className="text-xl font-semibold text-gray-900 mb-3">{title}</h3>
    <p className="text-gray-500 leading-relaxed">{description}</p>
  </motion.div>
);

const Features = () => {
  const sectionRef = useRef<HTMLElement>(null);
  const isInView = useInView(sectionRef, { once: true, margin: "-100px" });

  return (
    <section
      ref={sectionRef}
      className="py-20 md:py-32 bg-gray-50/50"
      id="features"
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Section header */}
        <motion.div
          initial="hidden"
          animate={isInView ? "visible" : "hidden"}
          variants={staggerContainerSlow}
          className="text-center mb-16"
        >
          <motion.div
            variants={fadeUp}
            className="inline-flex items-center px-4 py-1.5 rounded-full text-sm font-medium bg-orange-50 text-[#FE5C02] border border-orange-100 mb-4"
          >
            Features
          </motion.div>
          <motion.h2
            variants={fadeUp}
            className="font-display font-bold text-4xl md:text-5xl tracking-tight text-gray-900 mb-4"
          >
            Personalized Learning,
            <br className="hidden sm:block" /> Lightning Fast Results
          </motion.h2>
          <motion.p
            variants={fadeUp}
            className="text-lg text-gray-500 max-w-2xl mx-auto"
          >
            AI-powered micro-lessons that adapt to your pace, style, and
            schedule for maximum retention.
          </motion.p>
        </motion.div>

        {/* Feature cards grid */}
        <motion.div
          initial="hidden"
          animate={isInView ? "visible" : "hidden"}
          variants={staggerContainerSlow}
          className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6 md:gap-8"
        >
          <FeatureCard
            icon={
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-6 h-6">
                <path d="M12 2a10 10 0 1 0 10 10 4 4 0 1 1-4-4" />
                <path d="M12 8a4 4 0 1 0 4 4" />
                <circle cx="12" cy="12" r="1" />
              </svg>
            }
            title="AI Personalization"
            description="Advanced algorithms analyze your learning patterns and customize every lesson to match your unique style and pace."
          />
          <FeatureCard
            icon={
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-6 h-6">
                <circle cx="12" cy="12" r="10" />
                <polyline points="12 6 12 12 16 14" />
              </svg>
            }
            title="30-60 Second Lessons"
            description="Bite-sized micro-lessons designed to fit into any schedule. Learn during coffee breaks, commutes, or spare moments."
          />
          <FeatureCard
            icon={
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-6 h-6">
                <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z" />
                <polyline points="3.27 6.96 12 12.01 20.73 6.96" />
                <line x1="12" y1="22.08" x2="12" y2="12" />
              </svg>
            }
            title="Progress Tracking"
            description="Real-time analytics show your learning journey, retention rates, and skill mastery across all subjects."
          />
          <FeatureCard
            icon={
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-6 h-6">
                <path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.87a3.37 3.37 0 0 0-.94-2.61c3.14-.35 6.44-1.54 6.44-7A5.44 5.44 0 0 0 20 4.77 5.07 5.07 0 0 0 19.91 1S18.73.65 16 2.48a13.38 13.38 0 0 0-7 0C6.27.65 5.09 1 5.09 1A5.07 5.07 0 0 0 5 4.77a5.44 5.44 0 0 0-1.5 3.78c0 5.42 3.3 6.61 6.44 7A3.37 3.37 0 0 0 9 18.13V22" />
              </svg>
            }
            title="Multi-Topic Library"
            description="Access thousands of subjects from languages to coding, business skills to creative arts. New content added daily."
          />
          <FeatureCard
            icon={
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-6 h-6">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
              </svg>
            }
            title="Spaced Repetition"
            description="Science-backed review system ensures long-term retention by resurfacing content at optimal intervals."
          />
          <FeatureCard
            icon={
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-6 h-6">
                <polyline points="4 17 10 11 4 5" />
                <line x1="12" y1="19" x2="20" y2="19" />
              </svg>
            }
            title="Mobile & Desktop"
            description="Learn anywhere on any device. Your progress syncs seamlessly across all platforms in real-time."
          />
        </motion.div>
      </div>
    </section>
  );
};

export default Features;
