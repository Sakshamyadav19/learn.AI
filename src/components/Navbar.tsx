import { useState, useEffect } from "react";
import { Link, useNavigate, useLocation } from "react-router-dom";
import { Menu, X } from "lucide-react";
import { motion, AnimatePresence, useScroll, useMotionValueEvent } from "framer-motion";
import { isAuthenticated, clearAuth } from "@/lib/auth";
import { fadeUp, staggerContainer, buttonHover, buttonTap } from "@/lib/animations";

const navLinks = [
  { href: "#features", label: "Features" },
  { href: "#how-it-works", label: "How it Works" },
  { href: "#footer", label: "About" },
];

interface NavbarProps {
  onGetStarted: () => void;
}

const Navbar = ({ onGetStarted }: NavbarProps) => {
  const [isScrolled, setIsScrolled] = useState(false);
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [authenticated, setAuthenticated] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const { scrollY } = useScroll();

  useMotionValueEvent(scrollY, "change", (latest) => {
    setIsScrolled(latest > 10);
  });

  useEffect(() => {
    setAuthenticated(isAuthenticated());
  }, [location.pathname]);

  const handleLogout = () => {
    clearAuth();
    setAuthenticated(false);
    setIsMenuOpen(false);
    document.body.style.overflow = "";
    navigate("/");
  };

  const toggleMenu = () => {
    setIsMenuOpen(!isMenuOpen);
    document.body.style.overflow = !isMenuOpen ? "hidden" : "";
  };

  const closeMenu = () => {
    setIsMenuOpen(false);
    document.body.style.overflow = "";
  };

  return (
    <motion.header
      initial={{ y: -20, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.5, ease: [0.19, 1, 0.22, 1] }}
      className={`fixed top-0 left-0 right-0 z-50 py-4 transition-all duration-300 ${
        isScrolled
          ? "bg-[#F8F7F4]/80 backdrop-blur-lg border-b border-[#E7E5E4]"
          : "bg-transparent"
      }`}
    >
      <div className="max-w-7xl mx-auto flex items-center justify-between px-4 sm:px-6 lg:px-8">
        {/* Logo */}
        <Link
          to="/"
          className="flex items-center"
          onClick={() => {
            window.scrollTo({ top: 0, behavior: "smooth" });
            closeMenu();
          }}
          aria-label="Learn.AI"
        >
          <span className="font-display font-bold text-2xl text-[#1C1917]">
            Learn.AI
          </span>
        </Link>

        {/* Desktop Navigation - Center */}
        <nav className="hidden md:flex items-center space-x-10">
          {navLinks.map((link) => (
            <a
              key={link.href}
              href={link.href}
              className="text-[#78716C] hover:text-[#1C1917] text-sm font-medium transition-colors duration-200"
            >
              {link.label}
            </a>
          ))}
        </nav>

        {/* Desktop Right Side */}
        <div className="hidden md:flex items-center space-x-4">
          {authenticated ? (
            <button
              onClick={handleLogout}
              className="text-[#FE5C02] hover:text-[#E54D00] text-sm font-medium transition-colors duration-200"
            >
              Logout
            </button>
          ) : (
            <motion.button
              whileHover={buttonHover}
              whileTap={buttonTap}
              onClick={onGetStarted}
              className="px-6 py-2.5 rounded-full bg-[#FE5C02] text-white text-sm font-medium hover:bg-[#E54D00] transition-colors shadow-sm"
            >
              Get Started
            </motion.button>
          )}
        </div>

        {/* Mobile menu button */}
        <button
          className="md:hidden text-[#1C1917] p-3 focus:outline-none"
          onClick={toggleMenu}
          aria-label={isMenuOpen ? "Close menu" : "Open menu"}
        >
          {isMenuOpen ? <X size={24} /> : <Menu size={24} />}
        </button>
      </div>

      {/* Mobile Navigation */}
      <AnimatePresence>
        {isMenuOpen && (
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            transition={{ duration: 0.3, ease: [0.19, 1, 0.22, 1] }}
            className="fixed inset-0 z-40 bg-[#F8F7F4] flex flex-col pt-20 px-6 md:hidden"
          >
            <motion.nav
              variants={staggerContainer}
              initial="hidden"
              animate="visible"
              className="flex flex-col space-y-6 items-center mt-8"
            >
              {navLinks.map((link) => (
                <motion.div key={link.href} variants={fadeUp}>
                  <a
                    href={link.href}
                    className="text-xl font-medium text-[#1C1917] py-3 px-6"
                    onClick={closeMenu}
                  >
                    {link.label}
                  </a>
                </motion.div>
              ))}
              <motion.div variants={fadeUp}>
                {authenticated ? (
                  <button
                    onClick={handleLogout}
                    className="text-xl font-medium text-[#FE5C02] py-3 px-6"
                  >
                    Logout
                  </button>
                ) : (
                  <button
                    onClick={() => {
                      closeMenu();
                      onGetStarted();
                    }}
                    className="px-8 py-3 rounded-full bg-[#FE5C02] text-white font-medium hover:bg-[#E54D00] transition-colors"
                  >
                    Get Started
                  </button>
                )}
              </motion.div>
            </motion.nav>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.header>
  );
};

export default Navbar;
