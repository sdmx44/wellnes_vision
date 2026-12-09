import {
  Binary,
  BrainCircuit,
  CheckCircle,
  GitBranch,
  Image as ImageIcon,
  ScanLine,
  Sparkles,
  Waves,
} from "lucide-react";

export default function FeaturesSection() {
  const features = [
    {
      icon: ImageIcon,
      badge: "Preprocess",
      title: "Image Preprocessing & Orientation",
      description:
        "Every upload is decoded with OpenCV, optionally rotated to correct camera tilt, and converted to a single-channel grayscale image so the pipeline measures structure instead of colour.",
      highlights: [
        "JPG, PNG and BMP decoding",
        "Optional −360° to +360° rotation",
        "Grayscale conversion before analysis",
      ],
    },
    {
      icon: Waves,
      badge: "Smoothing",
      title: "Gaussian Blur Noise Control",
      description:
        "A Gaussian blur smooths sensor grain and fine texture before segmentation, so the threshold step responds to the subject boundary rather than isolated pixels.",
      highlights: [
        "Configurable odd kernel size",
        "Suppresses high-frequency noise",
        "Keeps the overall silhouette intact",
      ],
    },
    {
      icon: Binary,
      badge: "Segmentation",
      title: "Otsu Thresholding",
      description:
        "Otsu's method picks the threshold that best separates foreground from background using the image histogram. The service also detects inverted masks and normalises them.",
      highlights: [
        "Automatic threshold selection",
        "Inverted-mask detection",
        "Foreground ratio measurement",
      ],
    },
    {
      icon: GitBranch,
      badge: "Gradients",
      title: "Sobel & Prewitt Operators",
      description:
        "Both gradient operators compute horizontal and vertical derivatives. Running them side by side gives a more dependable picture of where the skin-spot or body outline changes sharply.",
      highlights: [
        "Sobel gradient magnitude",
        "Prewitt gradient magnitude",
        "Structural edge comparison",
      ],
    },
    {
      icon: ScanLine,
      badge: "Edges",
      title: "Canny Edge Detection",
      description:
        "Canny adds non-maximum suppression and hysteresis to produce thin, connected boundaries. Choose a low, medium or high threshold pair to suit your capture quality.",
      highlights: [
        "Low 50 / 150 preset",
        "Medium 100 / 200 preset",
        "High 150 / 250 preset",
      ],
    },
    {
      icon: BrainCircuit,
      badge: "Classification",
      title: "Neural Network Classification",
      description:
        "Four metrics feed a from-scratch NumPy network with eight ReLU hidden units and one sigmoid output. A quality gate flags unusable framing as Needs Re-capture.",
      highlights: [
        "4 inputs → 8 ReLU → 1 output",
        "Probability supplied with every result",
        "Clear, Re-check or Re-capture status",
      ],
    },
  ];

  return (
    <section
      id="features"
      className="relative w-full overflow-hidden border-b border-border bg-background py-20 sm:py-24"
    >
      {/* Background Grid */}
      <div
        className="pointer-events-none absolute inset-0 bg-grid-pattern opacity-30"
        aria-hidden="true"
      />

      <div className="relative mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="mx-auto max-w-3xl space-y-5 text-center">
          <div className="inline-flex items-center gap-2 border border-border bg-muted/40 px-3 py-1.5 text-[10px] font-semibold uppercase tracking-[0.15em] text-muted-foreground">
            <Sparkles className="h-3.5 w-3.5 text-primary" />
            <span>Computer-Vision Pipeline</span>
          </div>

          <h2 className="text-3xl font-bold tracking-[-0.035em] text-foreground sm:text-4xl lg:text-5xl">
            From raw pixels to a wellness signal.
          </h2>

          <p className="mx-auto max-w-2xl text-sm leading-relaxed text-muted-foreground sm:text-base">
            Each stage is inspectable: preprocessing, Gaussian blur, Otsu
            thresholding, Sobel and Prewitt gradients, Canny edges, and a small
            neural network that turns four measurements into a status.
          </p>
        </div>

        {/* Features Grid */}
        <div className="mt-14 grid grid-cols-1 border-l border-t border-border sm:grid-cols-2 lg:mt-16 lg:grid-cols-3">
          {features.map((feature, idx) => {
            const Icon = feature.icon;

            return (
              <article
                key={feature.badge}
                className="group relative flex min-h-[340px] flex-col justify-between border-b border-r border-border bg-background/70 p-6 transition-colors duration-200 hover:bg-muted/40 sm:p-7"
              >
                <div>
                  {/* Card Top */}
                  <div className="mb-7 flex items-center justify-between">
                    <div className="flex h-10 w-10 items-center justify-center border border-border bg-muted/40 transition-colors duration-200 group-hover:border-primary/40">
                      <Icon className="h-[18px] w-[18px] text-muted-foreground transition-colors duration-200 group-hover:text-primary" />
                    </div>

                    <span className="font-mono text-[10px] text-muted-foreground/50">
                      0{idx + 1}
                    </span>
                  </div>

                  {/* Badge */}
                  <div className="mb-3">
                    <span className="inline-flex items-center border border-border px-2 py-1 font-mono text-[9px] uppercase tracking-[0.12em] text-muted-foreground">
                      {feature.badge}
                    </span>
                  </div>

                  {/* Title */}
                  <h3 className="mb-3 text-lg font-semibold leading-snug tracking-tight text-foreground transition-colors group-hover:text-primary sm:text-xl">
                    {feature.title}
                  </h3>

                  {/* Description */}
                  <p className="text-[13px] leading-[1.8] text-muted-foreground">
                    {feature.description}
                  </p>
                </div>

                {/* Highlights */}
                <div className="mt-7 space-y-3 border-t border-border pt-5">
                  {feature.highlights.map((item) => (
                    <div
                      key={item}
                      className="flex items-start gap-2.5 text-xs text-muted-foreground"
                    >
                      <CheckCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" />

                      <span>{item}</span>
                    </div>
                  ))}
                </div>
              </article>
            );
          })}
        </div>
      </div>
    </section>
  );
}
