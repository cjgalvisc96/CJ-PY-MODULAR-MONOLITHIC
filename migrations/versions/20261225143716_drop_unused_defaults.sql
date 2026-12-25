-- The application sets these values itself (the ids are UUIDv7, generated in Python), so the
-- database defaults were never used and no longer matched the models.

-- Modify "ai_suggestions" table
ALTER TABLE "public"."ai_suggestions" ALTER COLUMN "id" DROP DEFAULT, ALTER COLUMN "status" DROP DEFAULT;
-- Modify "tasks" table
ALTER TABLE "public"."tasks" ALTER COLUMN "id" DROP DEFAULT, ALTER COLUMN "description" DROP DEFAULT, ALTER COLUMN "status" DROP DEFAULT;
-- Modify "users" table
ALTER TABLE "public"."users" ALTER COLUMN "id" DROP DEFAULT, ALTER COLUMN "role" DROP DEFAULT, ALTER COLUMN "is_active" DROP DEFAULT;
