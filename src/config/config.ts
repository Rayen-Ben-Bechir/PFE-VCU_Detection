export default () => ({
  jwt: {
    secret: process.env.AUTH_JWT_SECRET ?? '6f3c1d2a9b7e4f8a1c0d5e6f3a2b9c7d4e1f8a6b3c9d0e1f2a3b4c5d6e7f8a9',
    algorithm: process.env.AUTH_JWT_ALGORITHM ?? 'HS256',
  },
  database: {
    connectionString: process.env.MONGO_URL ?? 'mongodb://localhost:27017/vcu_db',
  },
});
