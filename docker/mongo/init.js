// Executed by the official image on first initialization of the data volume.
db.getSiblingDB("loty").createUser({
  user: "loty",
  pwd: process.env.MONGO_PASSWORD,
  roles: [{ role: "readWrite", db: "loty" }],
});
