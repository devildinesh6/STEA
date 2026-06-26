// frontend/src/components/ParticleCanvas.jsx
import { useEffect, useRef } from 'react';

const COLORS = [
  '#1a73e8', // blue
  '#ea4335', // red/pink
  '#f9ab00', // yellow/orange
  '#1e8e3e', // green
  '#805ad5', // purple
  '#e52592', // hot pink
];

export default function ParticleCanvas() {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animationFrameId;
    let width = (canvas.width = window.innerWidth);
    let height = (canvas.height = window.innerHeight);

    // Create particles
    const particleCount = Math.min(280, Math.floor((width * height) / 5000));
    const particles = [];

    for (let i = 0; i < particleCount; i++) {
      // Create a particle centered roughly around the middle
      const angle = Math.random() * Math.PI * 2;
      // Distribution: cluster closer to the center, similar to the screenshot
      const distance = Math.pow(Math.random(), 1.5) * Math.min(width, height) * 0.6;
      
      particles.push({
        x: width / 2 + Math.cos(angle) * distance,
        y: height / 2 + Math.sin(angle) * distance,
        // Small movement speed
        vx: (Math.random() - 0.5) * 0.4,
        vy: (Math.random() - 0.5) * 0.4,
        // Dash length and angle
        length: Math.random() * 4 + 2,
        angle: angle + Math.PI / 2 + (Math.random() - 0.5) * 0.5,
        color: COLORS[Math.floor(Math.random() * COLORS.length)],
        size: Math.random() * 2 + 1,
        alpha: Math.random() * 0.5 + 0.3,
        pulseSpeed: 0.005 + Math.random() * 0.01,
        pulseDir: Math.random() > 0.5 ? 1 : -1,
      });
    }

    const handleResize = () => {
      if (!canvas) return;
      width = canvas.width = window.innerWidth;
      height = canvas.height = window.innerHeight;
    };

    window.addEventListener('resize', handleResize);

    // Animation loop
    const animate = () => {
      ctx.clearRect(0, 0, width, height);

      // Draw each particle
      for (let i = 0; i < particles.length; i++) {
        const p = particles[i];

        // Update position
        p.x += p.vx;
        p.y += p.vy;

        // Keep inside bounds (wrap around with margin)
        const margin = 100;
        if (p.x < -margin) p.x = width + margin;
        if (p.x > width + margin) p.x = -margin;
        if (p.y < -margin) p.y = height + margin;
        if (p.y > height + margin) p.y = -margin;

        // Update opacity for a gentle twinkle/pulse effect
        p.alpha += p.pulseSpeed * p.pulseDir;
        if (p.alpha > 0.8) {
          p.alpha = 0.8;
          p.pulseDir = -1;
        } else if (p.alpha < 0.2) {
          p.alpha = 0.2;
          p.pulseDir = 1;
        }

        // Draw particle as a tiny dash (similar to the image background)
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.angle);
        ctx.beginPath();
        ctx.moveTo(-p.length / 2, 0);
        ctx.lineTo(p.length / 2, 0);
        ctx.strokeStyle = p.color;
        ctx.lineWidth = p.size;
        ctx.globalAlpha = p.alpha;
        ctx.stroke();
        ctx.restore();
      }

      animationFrameId = requestAnimationFrame(animate);
    };

    animate();

    return () => {
      window.removeEventListener('resize', handleResize);
      cancelAnimationFrame(animationFrameId);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      className="fixed inset-0 w-full h-full -z-10 pointer-events-none opacity-40 bg-white"
    />
  );
}
