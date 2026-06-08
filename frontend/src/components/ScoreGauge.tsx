import { scoreBand, formatScore } from '../utils/benchmark';

interface ScoreGaugeProps {
  score: number;
  compact?: boolean;
  label?: string;
}

export function ScoreGauge({ score, compact = false, label }: ScoreGaugeProps) {
  const band = scoreBand(score);
  const radius = compact ? 30 : 44;
  const circumference = 2 * Math.PI * radius;
  const dash = (score / 100) * circumference;

  return (
    <div className={`score-gauge ${compact ? 'score-gauge-compact' : ''}`} aria-label={`${label ?? 'Score'} ${formatScore(score)} sur 100`}>
      <svg viewBox="0 0 120 120" role="img" aria-hidden="true">
        <circle className="score-gauge-track" cx="60" cy="60" r={radius} />
        <circle
          className={`score-gauge-value ${band.className}`}
          cx="60"
          cy="60"
          r={radius}
          strokeDasharray={`${dash} ${circumference - dash}`}
          pathLength={circumference}
        />
      </svg>
      <div className="score-gauge-content">
        <strong>{formatScore(score, compact ? 0 : 1)}</strong>
        {!compact && <span>{band.label}</span>}
      </div>
    </div>
  );
}
