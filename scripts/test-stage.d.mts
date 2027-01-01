export const MERGE_SPECS: string[];
export function isProse(path: string): boolean;
export function fingerprint(lsFiles: string, node: string): string;
export function isLevelOnly(path: string): boolean;
export function touchedLevels(paths: readonly string[]): string[];
export function grepFor(levels: readonly string[], specs?: readonly string[]): string;
export function classifyFailures(report: unknown): { openFailures: string[]; realFailures: string[] };
