export default () => ({
  jwt: {
    secret: process.env.AUTH_JWT_SECRET,
    algorithm: process.env.AUTH_JWT_ALGORITHM ?? 'HS256',
  },
  database: {
    connectionString: process.env.MONGO_URL,
  },
});
