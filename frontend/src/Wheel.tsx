import { useEffect, useRef, useState } from 'react';
import './wheel.css';

const SECTOR_COUNT = 4;
const SECTOR_ANGLE = 360 / SECTOR_COUNT;

export function Wheel() {
  const disc = useRef<HTMLDivElement>(null);
  const animation = useRef<Animation | null>(null);
  const angle = useRef(0);
  const [spinning, setSpinning] = useState(false);
  const [showMessage, setShowMessage] = useState(false);

  useEffect(() => () => animation.current?.cancel(), []);

  async function spin() {
    const element = disc.current;
    if (!element || animation.current) return;

    const sector = Math.floor(Math.random() * SECTOR_COUNT);
    // The secret sector starts centered on the fixed pointer at zero degrees.
    const landingAngle = (360 - sector * SECTOR_ANGLE) % 360;
    const travel = 4 * 360 + (landingAngle - angle.current + 360) % 360;
    setShowMessage(false);
    setSpinning(true);

    const spinAnimation = element.animate(
      [
        { transform: `rotate(${angle.current}deg)` },
        { transform: `rotate(${angle.current + travel}deg)` },
      ],
      {
        duration: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 2400,
        easing: 'cubic-bezier(0.13, 0.72, 0.19, 1)',
        fill: 'forwards',
      },
    );
    animation.current = spinAnimation;

    try {
      await spinAnimation.finished;
    } catch {
      // Leaving the tab cancels its pending spin.
      return;
    }

    angle.current = landingAngle;
    element.style.transform = `rotate(${landingAngle}deg)`;
    spinAnimation.cancel();
    animation.current = null;
    setShowMessage(sector === 0);
    setSpinning(false);
  }

  return (
    <>
      <h1 className="wheel-title">Колесо удачи</h1>
      <section className="panel wheel-panel" aria-label="Колесо с четырьмя секторами">
        <div className="wheel-stage" aria-hidden="true">
          <div className="wheel-pointer" />
          <div className="wheel-disc" ref={disc}>
            <span className="level secret wheel-secret">secret · 3</span>
          </div>
          <div className="wheel-hub" />
        </div>
        <button className="btn btn-primary" type="button" disabled={spinning} onClick={spin}>
          {spinning ? 'Крутится…' : 'Крутить'}
        </button>
        <div role="status" className="wheel-result">
          {showMessage && <p className="notice bad">Лудомания — это плохо</p>}
        </div>
      </section>
    </>
  );
}
