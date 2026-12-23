export const bossAppearanceOptions = [
  ['regular', 'Respawn regular'], ['triggered', 'Acionado por mecanismo'],
  ['raid', 'Invasão'], ['event', 'Evento'], ['quest', 'Quest'],
  ['unique', 'Único'], ['unblockable', 'Não bloqueável'],
  ['lever_portal', 'Alavanca ou portal'], ['unknown', 'Não informado'],
];
/** A boss can match several mechanisms, e.g. a portal leading to a lever. */
export function matchesBossAppearance(row, selected) {
  const types = Array.isArray(row.appearance_types) ? row.appearance_types : [];
  return selected === 'all' || (selected === 'lever_portal' ? types.includes('lever') || types.includes('portal') : selected === 'unknown' ? types.length === 0 : types.includes(selected));
}
