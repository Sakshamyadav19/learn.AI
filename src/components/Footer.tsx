import { useRef } from "react";
import { motion, useInView } from "framer-motion";
import { fadeUp, staggerContainerSlow } from "@/lib/animations";

const Footer = () => {
  const footerRef = useRef<HTMLElement>(null);
  const isInView = useInView(footerRef, { once: true, margin: "-50px" });

  return (
    <motion.footer
      ref={footerRef}
      id="footer"
      initial="hidden"
      animate={isInView ? "visible" : "hidden"}
      variants={staggerContainerSlow}
      className="border-t border-[#E7E5E4] bg-[#F8F7F4]"
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 md:py-20">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-8 md:gap-12">
          {/* Brand */}
          <motion.div variants={fadeUp} className="col-span-2 md:col-span-1">
            <span className="font-display font-bold text-2xl text-[#1C1917]">
              Learn.AI
            </span>
            <p className="mt-4 text-[#78716C] max-w-xs leading-relaxed text-sm">
              AI-powered micro-lessons that help you learn any topic quickly and
              effectively.
            </p>
          </motion.div>

          {/* Product */}
          <motion.div variants={fadeUp}>
            <h4 className="font-semibold text-[#1C1917] mb-4 text-sm">
              Product
            </h4>
            <ul className="space-y-3">
              <li>
                <a
                  href="#features"
                  className="text-sm text-[#78716C] hover:text-[#FE5C02] transition-colors"
                >
                  Features
                </a>
              </li>
              <li>
                <a
                  href="#how-it-works"
                  className="text-sm text-[#78716C] hover:text-[#FE5C02] transition-colors"
                >
                  How it Works
                </a>
              </li>
              <li>
                <a
                  href="#hero"
                  className="text-sm text-[#78716C] hover:text-[#FE5C02] transition-colors"
                >
                  Get Started
                </a>
              </li>
            </ul>
          </motion.div>

          {/* Company */}
          <motion.div variants={fadeUp}>
            <h4 className="font-semibold text-[#1C1917] mb-4 text-sm">
              Company
            </h4>
            <ul className="space-y-3">
              <li>
                <a
                  href="#"
                  className="text-sm text-[#78716C] hover:text-[#FE5C02] transition-colors"
                >
                  About
                </a>
              </li>
              <li>
                <a
                  href="#"
                  className="text-sm text-[#78716C] hover:text-[#FE5C02] transition-colors"
                >
                  Blog
                </a>
              </li>
              <li>
                <a
                  href="#"
                  className="text-sm text-[#78716C] hover:text-[#FE5C02] transition-colors"
                >
                  Contact
                </a>
              </li>
            </ul>
          </motion.div>

          {/* Legal */}
          <motion.div variants={fadeUp}>
            <h4 className="font-semibold text-[#1C1917] mb-4 text-sm">
              Legal
            </h4>
            <ul className="space-y-3">
              <li>
                <a
                  href="#"
                  className="text-sm text-[#78716C] hover:text-[#FE5C02] transition-colors"
                >
                  Privacy Policy
                </a>
              </li>
              <li>
                <a
                  href="#"
                  className="text-sm text-[#78716C] hover:text-[#FE5C02] transition-colors"
                >
                  Terms of Service
                </a>
              </li>
            </ul>
          </motion.div>
        </div>

        {/* Bottom bar */}
        <motion.div
          variants={fadeUp}
          className="mt-16 pt-8 border-t border-[#E7E5E4] text-center"
        >
          <p className="text-sm text-[#A8A29E]">
            &copy; {new Date().getFullYear()} Learn.AI. All rights reserved.
          </p>
        </motion.div>
      </div>
    </motion.footer>
  );
};

export default Footer;
