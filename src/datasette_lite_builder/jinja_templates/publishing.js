// Shared by the page and module worker. Only published files may be imported.
const site = new URL("./", import.meta.url);
const extensions = new Map([
  ["url", /\.(db|sqlite|sqlite3)$/i],
  ["csv", /\.csv$/i],
  ["json", /\.(json|jsonl|ndjson)$/i],
  ["parquet", /\.parquet$/i],
  ["metadata", /\.(json|ya?ml)$/i],
]);

export function publishedFile(type, value) {
  const url = new URL(value, site);
  const local = url.origin === site.origin && url.pathname.startsWith(site.pathname)
    && !url.pathname.startsWith(site.pathname + "app/");
  const publication = url.origin === "https://pages.mysociety.org"
    && /^\/[\w-]+\/data\/[\w-]+\/[\w-][\w.-]*\/[\w-][\w.-]*$/.test(url.pathname);
  if ((!local && !publication) || !/^https?:$/.test(url.protocol)
      || url.username || url.password || url.search || url.hash
      || !/^\/[\w./-]+$/.test(url.pathname) || !extensions.get(type)?.test(url.pathname)) {
    throw new Error("Only published data files are allowed for " + type + ".");
  }
  return url.href;
}

export function validateStartup(settings) {
  if (!/^\d+\.\d+\.\d+$/.test(settings.ref) || settings.sqlite || settings.root
      || settings.configUrl || settings.configPairs?.length || settings.installUrls?.length
      || settings.repos?.length || settings.sqlUrls?.length) {
    throw new Error("This option is disabled for published sites.");
  }
  for (const type of ["url", "csv", "json", "parquet"]) {
    const key = type === "url" ? "sqliteUrls" : type + "Urls";
    settings[key] = (settings[key] || []).map(value => publishedFile(type, value));
  }
  if (settings.metadataUrl) settings.metadataUrl = publishedFile("metadata", settings.metadataUrl);
}
