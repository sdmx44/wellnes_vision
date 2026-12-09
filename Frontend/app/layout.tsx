import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import ThemeProvider from "./_components/ThemeProvider";
import { THEME_INIT_SCRIPT } from "./_lib/theme";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "WellnessVision — AI Visual Wellness & Posture Analysis",
  description:
    "Run a first-pass computer-vision self-check of skin-spot shape and symmetry, plus upper-body posture and shoulder alignment, with an OpenCV and neural-network pipeline.",
  keywords: [
    "visual wellness",
    "posture analysis",
    "skin spot analysis",
    "computer vision",
    "OpenCV",
    "FastAPI",
    "neural network",
  ],
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      suppressHydrationWarning
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <head>
        <script
          // Applies the saved/system theme before first paint to avoid flashing.
          dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }}
        />
      </head>
      <body className="min-h-full flex flex-col">
        <ThemeProvider>{children}</ThemeProvider>
      </body>
    </html>
  );
}
