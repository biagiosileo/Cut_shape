// Nella versione a file unico le risorse sono incorporate nella pagina
// (build_standalone in R/export.R); altrimenti si usa il percorso normale.
export const embedded = path => globalThis.LUMINA_FILES?.[path];
export const asset = path => embedded(path) ?? path;
