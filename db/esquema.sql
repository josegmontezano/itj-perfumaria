-- Somente para instalação em banco novo e vazio ou para testes.
BEGIN;
CREATE TABLE products(id integer PRIMARY KEY,name text NOT NULL,brand text NOT NULL,price_cents integer NOT NULL CHECK(price_cents>0),discount integer NOT NULL DEFAULT 0 CHECK(discount BETWEEN 0 AND 100),family text NOT NULL,notes text NOT NULL,stock integer CHECK(stock>=0),updated_at timestamptz NOT NULL DEFAULT now(),image_path text,description text NOT NULL DEFAULT '',active boolean NOT NULL DEFAULT true,version integer NOT NULL DEFAULT 1,discount_scope text NOT NULL DEFAULT 'cash_pix' CHECK (discount_scope IN ('cash','cash_pix')),source_url text);
CREATE TABLE stock_movements(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,product_id integer NOT NULL REFERENCES products(id),previous_stock integer,new_stock integer,changed_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE financial_entries(id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,direction text NOT NULL CHECK (direction IN ('income','expense')),description text NOT NULL,category text NOT NULL,amount_cents integer NOT NULL CHECK(amount_cents>0),entry_date date NOT NULL,status text NOT NULL CHECK (status IN ('pending','paid','cancelled')),payment_method text NOT NULL CHECK (payment_method IN ('pix','card','cash','transfer','other','unknown')),notes text NOT NULL DEFAULT '',version integer NOT NULL DEFAULT 1,created_at timestamptz NOT NULL DEFAULT now(),updated_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE financial_entry_history(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,entry_id integer NOT NULL REFERENCES financial_entries(id),action text NOT NULL,before_data jsonb,after_data jsonb NOT NULL,changed_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE itj_admin_sessions(token_hash text PRIMARY KEY,expires_at timestamptz NOT NULL);
CREATE TABLE itj_admin_login_limits(client_hash text PRIMARY KEY,window_start timestamptz NOT NULL DEFAULT now(),attempts integer NOT NULL DEFAULT 1);
CREATE TABLE itj_traffic(event_id uuid PRIMARY KEY,visitor_hash text NOT NULL,session_hash text NOT NULL,visited_at timestamptz NOT NULL DEFAULT now(),country varchar(2) NOT NULL DEFAULT '',region varchar(8) NOT NULL DEFAULT '',city varchar(120) NOT NULL DEFAULT '',device varchar(12) NOT NULL DEFAULT 'unknown');
CREATE INDEX itj_traffic_date ON itj_traffic(visited_at);
CREATE INDEX itj_traffic_visitor_date ON itj_traffic(visitor_hash,visited_at);
CREATE FUNCTION public.itj_track_stock()
 RETURNS trigger
 LANGUAGE plpgsql
AS $function$ BEGIN IF OLD.stock IS DISTINCT FROM NEW.stock THEN INSERT INTO stock_movements(product_id,previous_stock,new_stock) VALUES (NEW.id,OLD.stock,NEW.stock); END IF; NEW.updated_at=now(); NEW.version=OLD.version+1; RETURN NEW; END $function$;
CREATE TRIGGER itj_product_audit BEFORE UPDATE ON public.products FOR EACH ROW EXECUTE FUNCTION itj_track_stock();
CREATE FUNCTION public.itj_finance_version()
 RETURNS trigger
 LANGUAGE plpgsql
AS $function$ BEGIN NEW.version=OLD.version+1; NEW.updated_at=now(); RETURN NEW; END $function$;
CREATE TRIGGER itj_finance_version_trigger BEFORE UPDATE ON public.financial_entries FOR EACH ROW EXECUTE FUNCTION itj_finance_version();
CREATE FUNCTION public.itj_finance_history()
 RETURNS trigger
 LANGUAGE plpgsql
AS $function$ BEGIN IF TG_OP='INSERT' THEN INSERT INTO financial_entry_history(entry_id,action,after_data) VALUES(NEW.id,'insert',to_jsonb(NEW)); ELSE INSERT INTO financial_entry_history(entry_id,action,before_data,after_data) VALUES(NEW.id,'update',to_jsonb(OLD),to_jsonb(NEW)); END IF; RETURN NEW; END $function$;
CREATE TRIGGER itj_finance_history_trigger AFTER INSERT OR UPDATE ON public.financial_entries FOR EACH ROW EXECUTE FUNCTION itj_finance_history();
COMMIT;
