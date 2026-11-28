/* One shared read of the public config, campaigns and locations.
   The published bundles poll on their own; this gate keeps those calls off Django. */
(function () {
  if (window.__morgilloLiveRefresh) return;
  window.__morgilloLiveRefresh = true;
  var native = window.fetch.bind(window);
  var script = document.currentScript;
  var campaignMs = 5 * 60 * 1000;
  var locationMs = 10 * 60 * 1000;
  if (script && script.dataset) {
    var requestedCampaign = Number(script.dataset.campaignMs);
    var requestedLocation = Number(script.dataset.locationMs);
    if (requestedCampaign >= 1000) campaignMs = requestedCampaign;
    if (requestedLocation >= 1000) locationMs = requestedLocation;
  }
  var configTask = null;
  var campaigns = { at: 0, text: null, status: 200, task: null };
  var locations = { at: 0, text: null, status: 200, task: null };
  var visibleSince = 0;

  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "visible") visibleSince = Date.now();
  });

  function abortError() {
    try { return new DOMException("The operation was aborted.", "AbortError"); }
    catch {
      var error = new Error("The operation was aborted.");
      error.name = "AbortError";
      return error;
    }
  }

  function statusOf(status) {
    return status >= 200 && status <= 599 ? status : 503;
  }

  function responseFrom(entry) {
    return new Response(entry.text == null ? "" : entry.text, {
      status: statusOf(entry.status),
      headers: { "Content-Type": "application/json" },
    });
  }

  function honorSignal(promise, signal) {
    if (!signal) return promise;
    if (signal.aborted) return Promise.reject(abortError());
    return new Promise(function (resolve, reject) {
      function onAbort() { reject(abortError()); }
      signal.addEventListener("abort", onAbort, { once: true });
      promise.then(function (value) {
        signal.removeEventListener("abort", onAbort);
        resolve(value);
      }, function (error) {
        signal.removeEventListener("abort", onAbort);
        reject(error);
      });
    });
  }

  function requestUrl(input) {
    if (typeof input === "string") return input;
    if (input instanceof URL) return input.href;
    if (input && typeof input.url === "string") return input.url;
    return "";
  }

  function methodOf(input, init) {
    var method = init && init.method;
    if (!method && input && typeof input !== "string" && !(input instanceof URL) && input.method) method = input.method;
    return String(method || "GET").toUpperCase();
  }

  function signalOf(input, init) {
    if (init && init.signal) return init.signal;
    if (input && typeof input !== "string" && !(input instanceof URL) && input.signal) return input.signal;
    return null;
  }

  function kind(url) {
    try {
      var path = new URL(url, window.location.origin).pathname.replace(/\/+$/, "");
      if (path === "/morgillo-config.json") return "config";
      if (path === "/api/campaigns") return "campaigns";
      if (path === "/api/locations") return "locations";
    } catch {}
    return "";
  }

  function remember(entry, result) {
    entry.at = Date.now();
    entry.text = result.text;
    entry.status = statusOf(result.status);
  }

  function loadConfig() {
    if (!configTask) {
      configTask = native("/morgillo-config.json", { cache: "no-store", credentials: "omit" })
        .then(function (response) {
          return response.text().then(function (text) {
            return { status: response.ok ? statusOf(response.status) : statusOf(response.status || 503), text: response.ok ? text : "" };
          });
        })
        .catch(function () { return { status: 503, text: "" }; });
    }
    return configTask;
  }

  function start(entry, url) {
    if (!entry.task) {
      entry.task = native(url, { cache: "no-store", credentials: "omit" })
        .then(function (response) {
          return response.text().then(function (text) {
            return { status: response.status, text: text };
          });
        })
        .then(function (result) { remember(entry, result); })
        .catch(function () {
          if (entry.text == null) remember(entry, { status: 503, text: "" });
          else entry.at = Date.now();
        })
        .finally(function () { entry.task = null; });
    }
    var task = entry.task;
    return task.then(function () { return responseFrom(entry); });
  }

  function cached(entry) {
    return responseFrom(entry.at ? entry : { text: "", status: 503 });
  }

  function campaignsAllowed() {
    if (!campaigns.at) return true;
    if (document.visibilityState === "hidden") return false;
    return Date.now() - campaigns.at >= campaignMs;
  }

  function locationsAllowed() {
    if (!locations.at) return true;
    // The old bundle also polls on a timer. Only a return that itself happens
    // after the quiet period may reach Django; staying on the tab must not.
    return visibleSince - locations.at >= locationMs;
  }

  window.fetch = function (input, init) {
    try {
      var method = methodOf(input, init);
      if (method !== "GET" && method !== "HEAD") return native(input, init);
      var url = requestUrl(input);
      var type = kind(url);
      if (!type) return native(input, init);
      var signal = signalOf(input, init);
      if (type === "config") {
        return honorSignal(loadConfig().then(function (result) {
          return new Response(result.text, { status: statusOf(result.status), headers: { "Content-Type": "application/json" } });
        }), signal);
      }
      var entry = type === "campaigns" ? campaigns : locations;
      var allowed = type === "campaigns" ? campaignsAllowed() : locationsAllowed();
      return honorSignal(allowed || entry.task ? start(entry, url) : Promise.resolve(cached(entry)), signal);
    } catch {
      return native(input, init);
    }
  };
})();
