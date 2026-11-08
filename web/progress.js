/* Card marks stay in seikatsu-jp-progress-v1. "learning" is the notebook. */
const SeikatsuProgress = (() => {
  function nextIndexAfterMark(rowsBefore, index, id, rowsAfter) {
    if (!rowsBefore.length) return 0;
    const safeIndex = Math.min(Math.max(index, 0), rowsBefore.length - 1);
    if (!rowsBefore[safeIndex] || rowsBefore[safeIndex].id !== id) return safeIndex;
    if (!rowsAfter.length) return 0;
    const kept = rowsAfter[safeIndex] && rowsAfter[safeIndex].id === id;
    if (kept) return Math.min(safeIndex + 1, rowsAfter.length - 1);
    return Math.min(safeIndex, rowsAfter.length - 1);
  }

  const api = { nextIndexAfterMark };
  globalThis.SeikatsuProgress = api;
  return api;
})();
