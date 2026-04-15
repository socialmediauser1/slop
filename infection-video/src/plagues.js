export const PHONE_WIDTH = 1080;
export const PHONE_HEIGHT = 1920;
export const SIM_WIDTH = 540;
export const SIM_HEIGHT = 960;

const BASE_CONFIG = {
  cellCount: 220,
  immuneCount: 8,
  immuneSpeed: 1.35,
  durationSeconds: 60,
  fps: 60,
  width: SIM_WIDTH,
  height: SIM_HEIGHT,
  spreadRate: 0.01,
  killRate: 0.003,
};

export const PLAGUES = {
  sporefall: {
    name: 'Sporefall',
    tagline: 'Dead infected cells burst into spores.',
    abilities: [
      'Each infected death sprays spores into nearby cells.',
      'Immune kills can trigger chain reactions in dense clusters.',
      'Starts slow, then blooms once bodies pile up.',
    ],
    config: {
      spreadRate: 0.008,
      killRate: 0.003,
      immuneCount: 8,
      immuneSpeed: 1.35,
    },
    traits: {
      deathBurstRadius: 56,
      deathBurstChance: 0.62,
    },
  },
  phantom_fever: {
    name: 'Phantom Fever',
    tagline: 'Infected cells fade out of immune sight.',
    abilities: [
      'Cloaked infected vanish from immune targeting.',
      'Hidden cells drift faster and open side breaches.',
      'The swarm reappears in sharp, uneven bursts.',
    ],
    config: {
      spreadRate: 0.01,
      killRate: 0.002,
      immuneCount: 8,
      immuneSpeed: 1.4,
    },
    traits: {
      cloakCycle: 170,
      cloakDuration: 80,
      cloakRevealRadius: 34,
      cloakSpeedBoost: 1.55,
    },
  },
  howl_pox: {
    name: 'Howl Pox',
    tagline: 'Predator cells lunge at healthy targets in packs.',
    abilities: [
      'Infected hunt nearby healthy cells instead of drifting.',
      'Pack bonus accelerates clustered lunges.',
      'One cracked flank can collapse the whole arena.',
    ],
    config: {
      spreadRate: 0.007,
      killRate: 0.004,
      immuneCount: 7,
      immuneSpeed: 1.35,
    },
    traits: {
      huntRadius: 170,
      huntSpeed: 1.9,
      packRadius: 74,
      packSpeedBonus: 0.35,
    },
  },
};

export const DEFAULT_PLAGUE_ID = 'sporefall';

export const buildConfig = (plagueId = DEFAULT_PLAGUE_ID, overrides = {}) => {
  const plague = PLAGUES[plagueId] ?? PLAGUES[DEFAULT_PLAGUE_ID];
  return {
    ...BASE_CONFIG,
    ...plague.config,
    ...overrides,
    plagueId,
    disease: plague.name,
    plagueTagline: plague.tagline,
    plagueAbilities: plague.abilities,
    plagueTraits: plague.traits,
  };
};
