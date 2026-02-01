import { useState, useEffect } from "react";
import Navbar from "@/components/Navbar";
import Hero from "@/components/Hero";
import SocialProof from "@/components/SocialProof";
import HowItWorks from "@/components/HowItWorks";
import BentoFeatures from "@/components/BentoFeatures";
import CTASection from "@/components/CTASection";
import Footer from "@/components/Footer";
import AuthDialog from "@/components/AuthDialog";

interface IndexProps {
  autoOpenAuth?: boolean;
}

const Index = ({ autoOpenAuth }: IndexProps) => {
  const [showAuthDialog, setShowAuthDialog] = useState(false);

  useEffect(() => {
    if (autoOpenAuth) {
      setShowAuthDialog(true);
    }
  }, [autoOpenAuth]);

  const openAuth = () => setShowAuthDialog(true);

  return (
    <div className="min-h-screen bg-[#F8F7F4]">
      <Navbar onGetStarted={openAuth} />
      <main>
        <Hero onGetStarted={openAuth} />
        <SocialProof />
        <HowItWorks />
        <BentoFeatures />
        <CTASection onGetStarted={openAuth} />
      </main>
      <Footer />
      <AuthDialog open={showAuthDialog} onOpenChange={setShowAuthDialog} />
    </div>
  );
};

export default Index;
