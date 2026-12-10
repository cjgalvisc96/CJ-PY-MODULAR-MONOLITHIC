-- Remove multi-tenancy: drop the RLS policies and every tenant_id column.
-- Emails become globally unique (previously unique per tenant).

-- users -----------------------------------------------------------------------
DROP POLICY "tenant_isolation" ON "users";
ALTER TABLE "users" NO FORCE ROW LEVEL SECURITY;
ALTER TABLE "users" DISABLE ROW LEVEL SECURITY;
ALTER TABLE "users" DROP CONSTRAINT "uq_users_tenant_email";
ALTER TABLE "users" DROP COLUMN "tenant_id";
ALTER TABLE "users" ADD CONSTRAINT "uq_users_email" UNIQUE ("email");

-- tasks -----------------------------------------------------------------------
DROP POLICY "tenant_isolation" ON "tasks";
ALTER TABLE "tasks" NO FORCE ROW LEVEL SECURITY;
ALTER TABLE "tasks" DISABLE ROW LEVEL SECURITY;
ALTER TABLE "tasks" DROP COLUMN "tenant_id";

-- ai_suggestions --------------------------------------------------------------
DROP POLICY "tenant_isolation" ON "ai_suggestions";
ALTER TABLE "ai_suggestions" NO FORCE ROW LEVEL SECURITY;
ALTER TABLE "ai_suggestions" DISABLE ROW LEVEL SECURITY;
ALTER TABLE "ai_suggestions" DROP COLUMN "tenant_id";
