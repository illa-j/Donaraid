import {
  COINS,
  CONFETTI,
  EQ_BARS,
  EXHAUST,
  HEARTS,
} from '../../data/demo-effects';
import type { GiftId } from '../../data/gifts';
import { PixelIcon } from '../../ui/PixelIcon';
import type { CSSProperties } from 'react';

interface StreamParticlesProps {
  readonly id: GiftId;
}

/** Per-gift pixel particle layer shown on top of the 3D stream frame. */
export function StreamParticles({ id }: StreamParticlesProps) {
  if (id === 'rose') {
    return (
      <div className="fx-layer" aria-hidden="true">
        {HEARTS.map((heart, index) => (
          <span
            key={index}
            className="fx-heart"
            style={
              {
                left: `${heart.x}%`,
                bottom: `${heart.bottom}%`,
                '--dx': `${heart.dx}px`,
                '--dur': `${heart.dur}ms`,
                '--delay': `${heart.delay}ms`,
              } as CSSProperties
            }
          >
            <PixelIcon name="heart" size={heart.size} palette={heart.palette} />
          </span>
        ))}
      </div>
    );
  }

  if (id === 'lollipop') {
    return (
      <div className="fx-layer" aria-hidden="true">
        {CONFETTI.map((particle, index) => (
          <span
            key={index}
            className="fx-square"
            style={
              {
                '--x': `${particle.x}%`,
                '--y': `${particle.y}%`,
                '--dx': `${particle.dx}px`,
                '--dy': `${particle.dy}px`,
                '--rot': `${particle.rot}deg`,
                '--size': `${particle.size}px`,
                '--delay': `${particle.delay}ms`,
                '--dur': `${particle.dur}ms`,
                '--c': particle.color,
              } as CSSProperties
            }
          />
        ))}
      </div>
    );
  }

  if (id === 'guitar') {
    return (
      <div className="fx-layer" aria-hidden="true">
        <div className="fx-eq">
          {EQ_BARS.map((height, index) => (
            <span
              key={index}
              style={
                {
                  '--h': `${height}px`,
                  '--delay': `${index * 45}ms`,
                } as CSSProperties
              }
            />
          ))}
        </div>
      </div>
    );
  }

  if (id === 'rocket') {
    return (
      <div className="fx-layer" aria-hidden="true">
        {EXHAUST.map((particle, index) => (
          <span
            key={index}
            className="fx-square"
            style={
              {
                '--x': `${particle.x}%`,
                '--y': `${particle.y}%`,
                '--dx': `${particle.dx}px`,
                '--dy': `${particle.dy}px`,
                '--rot': `${particle.rot}deg`,
                '--size': `${particle.size}px`,
                '--delay': `${particle.delay}ms`,
                '--dur': `${particle.dur}ms`,
                '--c': particle.color,
              } as CSSProperties
            }
          />
        ))}
      </div>
    );
  }

  return (
    <div className="fx-layer" aria-hidden="true">
      {COINS.map((coin, index) => (
        <span
          key={index}
          className="fx-coin"
          style={
            {
              left: `${coin.x}%`,
              '--size': `${coin.size}px`,
              '--delay': `${coin.delay}ms`,
              '--dur': `${coin.dur}ms`,
              '--c': coin.color,
            } as CSSProperties
          }
        />
      ))}
    </div>
  );
}
