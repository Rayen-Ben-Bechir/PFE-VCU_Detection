export function validateEnvironment(environment: Record<string, unknown>) {
  const required = ['AUTH_JWT_SECRET', 'MONGO_URL'];
  const missing = required.filter((name) => !environment[name]);
  if (missing.length) {
    throw new Error(`Missing required environment variables: ${missing.join(', ')}`);
  }
  return environment;
}
