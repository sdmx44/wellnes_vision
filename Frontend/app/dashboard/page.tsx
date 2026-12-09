import type { Metadata } from "next";

import Footer from "../_components/Footer";
import Navbar from "../_components/Navbar";
import DashboardClient from "./_components/DashboardClient";

export const metadata: Metadata = {
  title: "Analysis Dashboard | WellnessVision",
  description:
    "Upload a skin-spot or posture image, run the OpenCV and neural-network pipeline, and review metrics, status and session history.",
};

export default function DashboardPage() {
  return (
    <div className="flex min-h-screen flex-col bg-background font-sans text-foreground">
      <Navbar />
      <DashboardClient />
      <Footer />
    </div>
  );
}
