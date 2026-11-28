export async function resolve(specifier, context, nextResolve) {
  const bare = specifier.startsWith("./") || specifier.startsWith("../");
  const file = specifier.slice(specifier.lastIndexOf("/") + 1);
  if (bare && file && !file.includes(".")) return nextResolve(`${specifier}.ts`, context);
  return nextResolve(specifier, context);
}
