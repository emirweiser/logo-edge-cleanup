// Extends app.json. PANEL_BASE is only set when exporting the web admin panel
// (served by the backend at /api/panel); normal dev/native builds are unchanged.
module.exports = ({ config }) => {
  if (!process.env.PANEL_BASE) return config;
  return { ...config, experiments: { ...(config.experiments || {}), baseUrl: process.env.PANEL_BASE } };
};
