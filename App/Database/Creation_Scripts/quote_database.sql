CREATE DATABASE IF NOT EXISTS quoteDB;
USE quoteDB;

CREATE TABLE quotes_table(
  guild_id BIGINT,
  message_id BIGINT,
  quote_string VARCHAR(65535),
  quoted VARCHAR(255),
  sent_time BIGINT,
  ctx VARCHAR(65535),
  PRIMARY KEY(guild_id, message_id)
);