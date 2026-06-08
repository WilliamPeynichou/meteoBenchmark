import type { Methodology } from '../types/weather';
import { buildMethodologyText, criterionLabels, formatPercent } from '../utils/benchmark';

interface MethodologyPanelProps {
  methodology: Methodology;
}

export function MethodologyPanel({ methodology }: MethodologyPanelProps) {
  return (
    <section className="panel methodology-panel" id="methodologie">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Transparence</p>
          <h2>Méthode de calcul et limites</h2>
          <p>{buildMethodologyText(methodology)}</p>
        </div>
      </div>
      <div className="methodology-grid">
        <article>
          <h3>Pondération du score global</h3>
          <ul className="weight-list">
            {methodology.weights.map((weight) => (
              <li key={weight.criterion}>
                <span>{criterionLabels[weight.criterion]}</span>
                <strong>{formatPercent(weight.weight)}</strong>
                <small>{weight.description}</small>
              </li>
            ))}
          </ul>
        </article>
        <article>
          <h3>Règles données manquantes</h3>
          <ul>
            {methodology.missingDataRules.map((rule) => (
              <li key={rule}>{rule}</li>
            ))}
          </ul>
        </article>
        <article>
          <h3>Choix des stations</h3>
          <ul>
            {methodology.stationSelectionRules.map((rule) => (
              <li key={rule}>{rule}</li>
            ))}
          </ul>
        </article>
        <article>
          <h3>Limites assumées</h3>
          <ul>
            {methodology.limitations.map((limitation) => (
              <li key={limitation}>{limitation}</li>
            ))}
          </ul>
        </article>
      </div>
    </section>
  );
}
