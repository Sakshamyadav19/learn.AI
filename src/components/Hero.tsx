import { ArrowRight } from "lucide-react";
import { motion, useScroll, useTransform } from "framer-motion";
import LottieAnimation from "./LottieAnimation";
import onlineTeachingAnimation from "@/assets/Online Teaching.json";
import {
  fadeUp,
  scaleIn,
  staggerContainer,
  buttonHover,
  buttonTap,
  floatAnimation,
  floatAnimationSlow,
  floatAnimationOffset,
} from "@/lib/animations";

interface HeroProps {
  onGetStarted: () => void;
}

const Hero = ({ onGetStarted }: HeroProps) => {
  const { scrollY } = useScroll();

  const orb1Y = useTransform(scrollY, [0, 600], [0, -80]);
  const orb2Y = useTransform(scrollY, [0, 600], [0, -40]);

  return (
    <section
      className="relative overflow-hidden bg-[#F8F7F4] pt-32 lg:pt-40 pb-20 lg:pb-32 min-h-screen flex items-center"
      id="hero"
    >
      {/* Gradient orbs */}
      <motion.div
        className="absolute -top-20 -right-20 w-[500px] h-[500px] bg-gradient-to-br from-orange-200/50 to-amber-100/40 rounded-full blur-3xl pointer-events-none"
        style={{ y: orb1Y }}
      />
      <motion.div
        className="absolute top-1/2 -left-32 w-80 h-80 bg-gradient-to-tr from-orange-100/40 to-yellow-50/30 rounded-full blur-3xl pointer-events-none"
        style={{ y: orb2Y }}
      />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative w-full">
        <div className="flex flex-col lg:flex-row gap-12 lg:gap-16 items-center">
          {/* Text content */}
          <motion.div
            className="w-full lg:w-1/2"
            variants={staggerContainer}
            initial="hidden"
            animate="visible"
          >
            <motion.h1
              variants={fadeUp}
              className="font-display font-bold text-4xl sm:text-5xl lg:text-6xl xl:text-7xl tracking-tight text-[#1C1917] leading-[1.1]"
            >
              Learn Anything
              <br />
              in <span className="text-[#FE5C02]">30 Seconds</span>
            </motion.h1>

            <motion.p
              variants={fadeUp}
              className="mt-6 text-lg sm:text-xl text-[#78716C] leading-relaxed max-w-lg"
            >
              AI-powered micro-lessons that adapt to your pace, style, and
              schedule. Type any topic, get a personalized lesson instantly.
            </motion.p>

            <motion.div
              variants={fadeUp}
              className="mt-8 flex flex-col sm:flex-row gap-4"
            >
              <motion.button
                whileHover={buttonHover}
                whileTap={buttonTap}
                onClick={onGetStarted}
                className="inline-flex items-center justify-center px-8 py-4 rounded-full bg-[#FE5C02] text-white font-medium text-base shadow-lg shadow-orange-500/25 hover:shadow-xl hover:shadow-orange-500/30 hover:bg-[#E54D00] transition-all"
              >
                Start Learning Free
                <ArrowRight className="ml-2 w-4 h-4" />
              </motion.button>
              <motion.a
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                href="#how-it-works"
                className="inline-flex items-center justify-center px-8 py-4 rounded-full border border-[#E7E5E4] text-[#1C1917] font-medium hover:border-[#A8A29E] transition-colors"
              >
                See how it works
              </motion.a>
            </motion.div>

            {/* Floating stat badges */}
            <motion.div
              variants={fadeUp}
              className="mt-12 flex flex-wrap gap-3"
            >
              <motion.div
                animate={floatAnimation}
                className="inline-flex items-center px-4 py-2 rounded-full bg-white border border-[#E7E5E4] shadow-sm text-sm"
              >
                <span className="font-semibold text-[#1C1917]">10K+</span>
                <span className="ml-1.5 text-[#78716C]">Learners</span>
              </motion.div>
              <motion.div
                animate={floatAnimationSlow}
                className="inline-flex items-center px-4 py-2 rounded-full bg-white border border-[#E7E5E4] shadow-sm text-sm"
              >
                <span className="font-semibold text-[#1C1917]">30s</span>
                <span className="ml-1.5 text-[#78716C]">Lessons</span>
              </motion.div>
              <motion.div
                animate={floatAnimationOffset}
                className="inline-flex items-center px-4 py-2 rounded-full bg-[#FFF3ED] border border-[#FE5C02]/20 shadow-sm text-sm"
              >
                <span className="font-semibold text-[#FE5C02]">AI</span>
                <span className="ml-1.5 text-[#78716C]">Powered</span>
              </motion.div>
            </motion.div>
          </motion.div>

          {/* Lottie animation */}
          <motion.div
            className="w-full lg:w-1/2"
            variants={scaleIn}
            initial="hidden"
            animate="visible"
          >
            <div className="bg-white rounded-3xl shadow-elegant p-4 sm:p-6 border border-[#E7E5E4]">
              <LottieAnimation
                animationPath={onlineTeachingAnimation}
                className="w-full h-auto max-w-lg mx-auto"
                loop={true}
                autoplay={true}
              />
            </div>
          </motion.div>
        </div>
      </div>
    </section>
  );
};

export default Hero;
