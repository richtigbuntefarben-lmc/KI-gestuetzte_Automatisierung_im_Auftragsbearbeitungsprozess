{\rtf1\ansi\ansicpg1252\cocoartf2709
\cocoatextscaling0\cocoaplatform0{\fonttbl\f0\fswiss\fcharset0 Helvetica;\f1\froman\fcharset0 Times-Bold;\f2\froman\fcharset0 Times-Roman;
}
{\colortbl;\red255\green255\blue255;\red0\green0\blue0;}
{\*\expandedcolortbl;;\cssrgb\c0\c0\c0;}
\paperw11900\paperh16840\margl1440\margr1440\vieww18580\viewh11820\viewkind0
\pard\tx566\tx1133\tx1700\tx2267\tx2834\tx3401\tx3968\tx4535\tx5102\tx5669\tx6236\tx6803\pardirnatural\partightenfactor0

\f0\fs24 \cf0 -- =====================================================================\
-- Enterprise AI Intelligent Order Processing \'96 Relationales Datenbankschema\
\pard\tx566\tx1133\tx1700\tx2267\tx2834\tx3401\tx3968\tx4535\tx5102\tx5669\tx6236\tx6803\pardirnatural\partightenfactor0
\cf0 --\
-- MySQL 8.0 (InnoDB, utf8mb4)\
\pard\tx566\tx1133\tx1700\tx2267\tx2834\tx3401\tx3968\tx4535\tx5102\tx5669\tx6236\tx6803\pardirnatural\partightenfactor0
\cf0 -- Grundlage: docs/data-model.png, docs/architecture.md (Abschnitt 8)\
--\
-- Das Skript legt zwei getrennte Datenbanken an:\
--   order_processing  \'96 Datenbank des Order Services\
--   erp_simulation    \'96 Datenbank der ERP-Simulation\
-- Zwischen beiden gibt es KEINE Verkn\'fcpfung durch Fremdschl\'fcssel. \
-- Die Verbindung entsteht allein \'fcber die REST-Schnittstelle S4 (siehe interfaces.md).\
--\
-- Ausf\'fchren: mysql -u root -p < data/schema.sql\
\
-- =====================================================================\
\
DROP DATABASE IF EXISTS order_processing;\
CREATE DATABASE order_processing\
  CHARACTER SET utf8mb4\
  COLLATE utf8mb4_unicode_ci;\
\
USE order_processing;\
\
-- =====================================================================\
-- 1. STAMMDATEN\
-- =====================================================================\
\
-- Kunden. customer_id und country stammen aus UCI Online Retail II (siehe Technologiefluss),\
-- name und email_domain fehlen in diesem Datensatz und werden erg\'e4nzt.\
CREATE TABLE customer (\
  customer_id   VARCHAR(20)   NOT NULL,               -- UCI CustomerID\
  name          VARCHAR(200)  NOT NULL,               -- erg\'e4nzen\
  email_domain  VARCHAR(100)  NULL,                   -- erg\'e4nzen, z. B. zipf-gmbh.de\
  country       VARCHAR(100)  NULL,                   -- UCI Country\
  active        BOOLEAN       NOT NULL DEFAULT TRUE,\
  CONSTRAINT pk_customer PRIMARY KEY (customer_id),\
  CONSTRAINT uq_customer_email_domain UNIQUE (email_domain)\
) ENGINE = InnoDB;\
\
-- Niederlassungen bzw. Lieferorte eines Kunden (synthetisch).\
-- Hinweis 3NF: postal_code und city werden gemeinsam gespeichert, weil\
-- eine Postleitzahl in Deutschland nicht eindeutig einen Ort bestimmt.\
-- Es besteht daher keine funktionale Abh\'e4ngigkeit postal_code -> city.\
-- \
CREATE TABLE customer_branch (\
  branch_id     INT           NOT NULL AUTO_INCREMENT,\
  customer_id   VARCHAR(20)   NOT NULL,\
  name          VARCHAR(200)  NULL,\
  street        VARCHAR(200)  NULL,\
  postal_code   VARCHAR(10)   NULL,\
  city          VARCHAR(100)  NOT NULL,\
  CONSTRAINT pk_customer_branch PRIMARY KEY (branch_id),\
  CONSTRAINT fk_branch_customer FOREIGN KEY (customer_id)\
    REFERENCES customer (customer_id)\
    ON UPDATE CASCADE ON DELETE RESTRICT\
) ENGINE = InnoDB;\
\
-- Artikel. article_number, name und unit_price stammen aus UCI Online\
-- Retail II (StockCode, Description, Price). Merkmale sind optional.\
CREATE TABLE article (\
  article_id      INT            NOT NULL AUTO_INCREMENT,\
  article_number  VARCHAR(20)    NOT NULL,            -- UCI StockCode\
  name            VARCHAR(255)   NOT NULL,            -- UCI Description\
  category        VARCHAR(100)   NULL,\
  color           VARCHAR(50)    NULL,\
  format          VARCHAR(50)    NULL,\
  unit            VARCHAR(20)    NOT NULL DEFAULT 'St\'fcck',\
  unit_price      DECIMAL(10,2)  NOT NULL,            -- UCI Price\
  active          BOOLEAN        NOT NULL DEFAULT TRUE,\
  CONSTRAINT pk_article PRIMARY KEY (article_id),\
  CONSTRAINT uq_article_number UNIQUE (article_number),\
  CONSTRAINT ck_article_price CHECK (unit_price >= 0)\
) ENGINE = InnoDB;\
\
-- Alternative Bezeichnungen je Artikel (z. B. deutsche \'dcbersetzungen,\
-- h\'e4ufige Schreibweisen). Grundlage f\'fcr den Abgleich mit RapidFuzz.\
CREATE TABLE article_alias (\
  alias_id    INT           NOT NULL AUTO_INCREMENT,\
  article_id  INT           NOT NULL,\
  alias_text  VARCHAR(255)  NOT NULL,\
  CONSTRAINT pk_article_alias PRIMARY KEY (alias_id),\
  CONSTRAINT uq_article_alias UNIQUE (article_id, alias_text),\
  CONSTRAINT fk_alias_article FOREIGN KEY (article_id)\
    REFERENCES article (article_id)\
    ON DELETE CASCADE\
) ENGINE = InnoDB;\
\
-- Vektoren der Artikelbezeichnungen 
\f1\b \expnd0\expndtw0\kerning0
\outl0\strokewidth0 \strokec2 Technologiefluss:
\f2\b0  \'84Hugging Face / Sentence Transformers
\f0 \kerning1\expnd0\expndtw0 \outl0\strokewidth0 .\
-- Der Vektor wird als Bin\'e4rwert gespeichert und als Ganzes gelesen.\
CREATE TABLE article_embedding (\
  embedding_id  INT           NOT NULL AUTO_INCREMENT,\
  article_id    INT           NOT NULL,\
  model_name    VARCHAR(100)  NOT NULL,\
  embedding_vector  BLOB      NOT NULL,\
  created_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,\
  CONSTRAINT pk_article_embedding PRIMARY KEY (embedding_id),\
  CONSTRAINT uq_embedding_article_model UNIQUE (article_id, model_name),\
  CONSTRAINT fk_embedding_article FOREIGN KEY (article_id)\
    REFERENCES article (article_id)\
    ON DELETE CASCADE\
) ENGINE = InnoDB;\
\
\
\pard\tx566\tx1133\tx1700\tx2267\tx2834\tx3401\tx3968\tx4535\tx5102\tx5669\tx6236\tx6803\pardirnatural\partightenfactor0
\cf0 -- \
\pard\tx566\tx1133\tx1700\tx2267\tx2834\tx3401\tx3968\tx4535\tx5102\tx5669\tx6236\tx6803\pardirnatural\partightenfactor0
\cf0 -- =====================================================================\
-- 2. BESTELLUNGEN\
-- =====================================================================\
\
-- Kopfdaten einer Bestellung.\
-- raw_input enth\'e4lt die Rohdaten aus pypdf / OpenPyXL als ein Dokument.\
-- Es wird nur als Ganzes gespeichert und gelesen, nicht nach einzelnen\
-- Feldern abgefragt (keine Verletzung der 1. Normalform im Sinne des Modells).\
-- Die ERP-Auftragsnummer steht nur in erp_transmission (keine Redundanz).\
\
CREATE TABLE orders (\
  order_id               INT           NOT NULL AUTO_INCREMENT,\
  source_channel         VARCHAR(10)   NOT NULL,\
  source_ref             VARCHAR(500)  NOT NULL,      -- Pfad des Originaldokuments\
  raw_input              JSON          NULL,          -- Rohdaten (JSON)\
  sender                 VARCHAR(255)  NULL,\
  subject                VARCHAR(500)  NULL,\
  received_at            DATETIME      NOT NULL,\
  content_hash           CHAR(64)      NOT NULL,      -- SHA-256, Duplikaterkennung (FA-24)\
  status                 VARCHAR(30)   NOT NULL DEFAULT 'imported',\
  customer_id            VARCHAR(20)   NULL,          -- erst nach Abgleich gesetzt (FA-16)\
  branch_id              INT           NULL,\
  delivery_date          DATE          NULL,\
  delivery_location_raw  VARCHAR(255)  NULL,\
  related_order_id       INT           NULL,          -- Erg\'e4nzung zu bestehender Bestellung (FA-25)\
  created_at             DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,\
  updated_at             DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP\
                                       ON UPDATE CURRENT_TIMESTAMP,\
  CONSTRAINT pk_orders PRIMARY KEY (order_id),\
  CONSTRAINT ck_orders_channel CHECK (source_channel IN ('email', 'pdf', 'excel')),\
  CONSTRAINT ck_orders_status CHECK (status IN (\
    'imported', 'import_failed', 'extracted', 'auto_approved', 'review_required',\
    'approved', 'rejected', 'transmission_retry', 'transmission_failed',\
    'transmitted', 'not_transmittable')),\
  CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id)\
    REFERENCES customer (customer_id)\
    ON UPDATE CASCADE ON DELETE RESTRICT,\
  CONSTRAINT fk_orders_branch FOREIGN KEY (branch_id)\
    REFERENCES customer_branch (branch_id)\
    ON DELETE SET NULL,\
  CONSTRAINT fk_orders_related FOREIGN KEY (related_order_id)\
    REFERENCES orders (order_id)\
    ON DELETE SET NULL\
) ENGINE = InnoDB;\
\
CREATE INDEX ix_orders_status       ON orders (status);\
CREATE INDEX ix_orders_content_hash ON orders (content_hash);\
CREATE INDEX ix_orders_received_at  ON orders (received_at);\
\
-- Bestellpositionen.\
-- product_raw, color und format sind die Angaben aus dem Bestelltext,\
-- nicht die Merkmale des Artikels. \
-- unit_price ist der Preis zum Bestellzeitpunkt und bleibt bei sp\'e4teren Preis\'e4nderungen erhalten.\
-- source_text und confidence: TA-01 Quellenangabe je Wert\
\pard\tx566\tx1133\tx1700\tx2267\tx2834\tx3401\tx3968\tx4535\tx5102\tx5669\tx6236\tx6803\pardirnatural\partightenfactor0
\cf0 -- \
\pard\tx566\tx1133\tx1700\tx2267\tx2834\tx3401\tx3968\tx4535\tx5102\tx5669\tx6236\tx6803\pardirnatural\partightenfactor0
\cf0 CREATE TABLE order_item (\
  item_id             INT            NOT NULL AUTO_INCREMENT,\
  order_id            INT            NOT NULL,\
  position_no         INT            NOT NULL,\
  product_raw         VARCHAR(255)   NOT NULL,\
  product_normalized  VARCHAR(255)   NULL,\
  color               VARCHAR(50)    NULL,\
  format              VARCHAR(50)    NULL,\
  quantity            DECIMAL(10,2)  NULL,            -- oder INT?????, NULL = nicht angegeben (FA-09 KI darf keine Angaben erfinden)\
  unit                VARCHAR(20)    NULL,\
  article_id          INT            NULL,            -- erst nach Abgleich gesetzt\
  unit_price          DECIMAL(10,2)  NULL,\
  match_status        VARCHAR(20)    NOT NULL DEFAULT 'not_found',\
  source_text         VARCHAR(500)   NULL,\
  confidence          DECIMAL(4,3)   NULL,\
  CONSTRAINT pk_order_item PRIMARY KEY (item_id),\
  CONSTRAINT uq_order_item_position UNIQUE (order_id, position_no),\
  CONSTRAINT ck_item_match_status CHECK (match_status IN ('matched', 'ambiguous', 'not_found')),\
  CONSTRAINT ck_item_confidence CHECK (confidence IS NULL OR confidence BETWEEN 0 AND 1),\
  CONSTRAINT fk_item_order FOREIGN KEY (order_id)\
    REFERENCES orders (order_id)\
    ON DELETE CASCADE,\
  CONSTRAINT fk_item_article FOREIGN KEY (article_id)\
    REFERENCES article (article_id)\
    ON DELETE RESTRICT\
) ENGINE = InnoDB;\
\
-- M\'f6gliche Artikel bei mehrdeutiger Zuordnung (FA-19).\
-- Der Gesamtwert wird nicht gespeichert, sondern in der Sicht\
-- v_match_candidate berechnet (sonst g\'e4be es eine Abh\'e4ngigkeit zwischen Nichtschl\'fcssel-\
-- attributen = Verletzung der 3. Normalform).\
CREATE TABLE match_candidate (\
  candidate_id    INT           NOT NULL AUTO_INCREMENT,\
  item_id         INT           NOT NULL,\
  article_id      INT           NOT NULL,\
  fuzzy_score     DECIMAL(4,3)  NOT NULL,             -- RapidFuzz\
  semantic_score  DECIMAL(4,3)  NOT NULL,             -- Sentence Transformers\
  CONSTRAINT pk_match_candidate PRIMARY KEY (candidate_id),\
  CONSTRAINT uq_candidate_item_article UNIQUE (item_id, article_id),\
  CONSTRAINT ck_candidate_scores CHECK (\
    fuzzy_score BETWEEN 0 AND 1 AND semantic_score BETWEEN 0 AND 1),\
  CONSTRAINT fk_candidate_item FOREIGN KEY (item_id)\
    REFERENCES order_item (item_id)\
    ON DELETE CASCADE,\
  CONSTRAINT fk_candidate_article FOREIGN KEY (article_id)\
    REFERENCES article (article_id)\
    ON DELETE CASCADE\
) ENGINE = InnoDB;\
\
-- =====================================================================\
-- 3. VERARBEITUNG, PROTOKOLL UND KENNZAHLEN\
-- =====================================================================\
\
-- Antwort des LLM (Qwen \'fcber Ollama) je Extraktionslauf.\
CREATE TABLE extraction (\
  extraction_id   INT           NOT NULL AUTO_INCREMENT,\
  order_id        INT           NOT NULL,\
  model_name      VARCHAR(100)  NOT NULL,             -- z. B. qwen2.5:7b\
  prompt_version  VARCHAR(20)   NOT NULL,\
  raw_response    JSON          NULL,\
  schema_valid    BOOLEAN       NOT NULL,\
  created_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,\
  CONSTRAINT pk_extraction PRIMARY KEY (extraction_id),\
  CONSTRAINT fk_extraction_order FOREIGN KEY (order_id)\
    REFERENCES orders (order_id)\
    ON DELETE CASCADE\
) ENGINE = InnoDB;\
\
-- Pr\'fcfprotokoll der Qualit\'e4tspr\'fcfung (FA-27).\
-- Bezieht sich eine Pr\'fcfung auf eine Position, wird sie \'fcber\
-- (order_id, position_no) referenziert. So h\'e4ngt order_id nicht\
-- zus\'e4tzlich von einer item_id ab (3. Normalform).\
-- run_no: 1 = erste Pr\'fcfung, 2 und h\'f6her = Pr\'fcfung nach Korrektur.\
CREATE TABLE validation_check (\
  check_id     INT           NOT NULL AUTO_INCREMENT,\
  order_id     INT           NOT NULL,\
  position_no  INT           NULL,                    -- NULL = Pr\'fcfung der Kopfdaten\
  run_no       INT           NOT NULL DEFAULT 1,\
  check_type   VARCHAR(50)   NOT NULL,\
  result       VARCHAR(255)  NOT NULL,\
  measure      VARCHAR(255)  NOT NULL,\
  severity     VARCHAR(10)   NOT NULL,\
  created_at   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,\
  CONSTRAINT pk_validation_check PRIMARY KEY (check_id),\
  CONSTRAINT ck_check_severity CHECK (severity IN ('info', 'warning', 'error')),\
  CONSTRAINT ck_check_run CHECK (run_no >= 1),\
  CONSTRAINT fk_check_order FOREIGN KEY (order_id)\
    REFERENCES orders (order_id)\
    ON DELETE CASCADE,\
  CONSTRAINT fk_check_item FOREIGN KEY (order_id, position_no)\
    REFERENCES order_item (order_id, position_no)\
    ON DELETE CASCADE\
) ENGINE = InnoDB;\
\
-- Manuelle Aktionen der Mitarbeiter (FA-31, FA-32).\
CREATE TABLE review_action (\
  action_id    INT           NOT NULL AUTO_INCREMENT,\
  order_id     INT           NOT NULL,\
  position_no  INT           NULL,                    -- NULL = Aktion auf Kopfdaten\
  user_name    VARCHAR(100)  NOT NULL,\
  action_type  VARCHAR(30)   NOT NULL,\
  field_name   VARCHAR(100)  NULL,\
  old_value    VARCHAR(500)  NULL,\
  new_value    VARCHAR(500)  NULL,\
  comment      VARCHAR(1000) NULL,                    -- Begr\'fcndung\
  created_at   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,\
  CONSTRAINT pk_review_action PRIMARY KEY (action_id),\
  CONSTRAINT ck_action_type CHECK (action_type IN (\
    'correct', 'select_article', 'approve', 'reject',\
    'release_retransmit', 'mark_not_transmittable')),\
  CONSTRAINT ck_action_comment CHECK (\
    action_type <> 'mark_not_transmittable' OR comment IS NOT NULL),\
  CONSTRAINT fk_action_order FOREIGN KEY (order_id)\
    REFERENCES orders (order_id)\
    ON DELETE CASCADE,\
  CONSTRAINT fk_action_item FOREIGN KEY (order_id, position_no)\
    REFERENCES order_item (order_id, position_no)\
    ON DELETE CASCADE\
) ENGINE = InnoDB;\
\
-- Jeder \'dcbertragungsversuch an das ERP (FA-35, FA-36, FA-37).\
-- http_status ist leer, wenn das ERP nicht geantwortet hat (Zeit\'fcberschreitung).\
CREATE TABLE erp_transmission (\
  transmission_id   INT            NOT NULL AUTO_INCREMENT,\
  order_id          INT            NOT NULL,\
  attempt_no        INT            NOT NULL,\
  already_in_erp    BOOLEAN        NOT NULL DEFAULT FALSE,  -- Ergebnis \'84ERP Status pr\'fcfen\'93\
  idempotency_key   VARCHAR(100)   NOT NULL,\
  request_payload   JSON           NULL,\
  http_status       SMALLINT       NULL,\
  error_type        VARCHAR(10)    NULL,\
  erp_order_number  VARCHAR(30)    NULL,\
  error_message     VARCHAR(1000)  NULL,\
  next_retry_at     DATETIME       NULL,\
  sent_at           DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,\
  CONSTRAINT pk_erp_transmission PRIMARY KEY (transmission_id),\
  CONSTRAINT uq_transmission_attempt UNIQUE (order_id, attempt_no),\
  CONSTRAINT ck_transmission_error_type CHECK (\
    error_type IS NULL OR error_type IN ('technical', 'business')),\
  CONSTRAINT fk_transmission_order FOREIGN KEY (order_id)\
    REFERENCES orders (order_id)\
    ON DELETE CASCADE\
) ENGINE = InnoDB;\
\
-- Jeder Statuswechsel (Grundlage aller Kennzahlen, FA-38, FA-39).\
CREATE TABLE process_event (\
  event_id     INT          NOT NULL AUTO_INCREMENT,\
  order_id     INT          NOT NULL,\
  event_type   VARCHAR(50)  NOT NULL,\
  status_from  VARCHAR(30)  NULL,\
  status_to    VARCHAR(30)  NOT NULL,\
  actor        VARCHAR(10)  NOT NULL DEFAULT 'system',\
  created_at   DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),\
  CONSTRAINT pk_process_event PRIMARY KEY (event_id),\
  CONSTRAINT ck_event_actor CHECK (actor IN ('system', 'user')),\
  CONSTRAINT fk_event_order FOREIGN KEY (order_id)\
    REFERENCES orders (order_id)\
    ON DELETE CASCADE\
) ENGINE = InnoDB;\
\
CREATE INDEX ix_event_order_time ON process_event (order_id, created_at);\
\
-- =====================================================================\
-- 4. EVALUATION\
-- =====================================================================\
\
-- Soll-Ergebnis je Testbestellung (Ground Truth).\
-- expected_json wird als Ganzes mit dem Ergebnis verglichen.\
CREATE TABLE ground_truth (\
  gt_id          INT           NOT NULL AUTO_INCREMENT,\
  order_id       INT           NOT NULL,\
  test_case      VARCHAR(50)   NOT NULL,\
  expected_json  JSON          NOT NULL,\
  created_at     DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,\
  CONSTRAINT pk_ground_truth PRIMARY KEY (gt_id),\
  CONSTRAINT uq_ground_truth_order UNIQUE (order_id),\
  CONSTRAINT fk_ground_truth_order FOREIGN KEY (order_id)\
    REFERENCES orders (order_id)\
    ON DELETE CASCADE\
) ENGINE = InnoDB;\
\
-- =====================================================================\
-- 5. SICHTEN (berechnete Werte, nicht gespeichert)\
-- =====================================================================\
\
-- Gesamtwert der Artikelkandidaten (Gewichtung siehe interfaces.md, Abschnitt 6).\
CREATE VIEW v_match_candidate AS\
SELECT\
  mc.candidate_id,\
  mc.item_id,\
  mc.article_id,\
  mc.fuzzy_score,\
  mc.semantic_score,\
  ROUND(0.5 * mc.fuzzy_score + 0.5 * mc.semantic_score, 3) AS total_score\
FROM match_candidate mc;\
\
-- Bestell\'fcbersicht mit Kunde und ERP-Auftragsnummer (FA-41).\
CREATE VIEW v_order_overview AS\
SELECT\
  o.order_id,\
  o.received_at,\
  o.source_channel,\
  o.customer_id,\
  c.name AS customer_name,\
  o.status,\
  t.erp_order_number\
FROM orders o\
LEFT JOIN customer c\
  ON c.customer_id = o.customer_id\
LEFT JOIN erp_transmission t\
  ON t.order_id = o.order_id\
 AND t.erp_order_number IS NOT NULL;\
\
\
-- =====================================================================\
-- 6. ERP-SIMULATION (separate Datenbank)\
-- =====================================================================\
\
DROP DATABASE IF EXISTS erp_simulation;\
CREATE DATABASE erp_simulation\
  CHARACTER SET utf8mb4\
  COLLATE utf8mb4_unicode_ci;\
\
USE erp_simulation;\
\
-- Im ERP angelegte Auftr\'e4ge.\
-- source_order_id erm\'f6glicht die Pr\'fcfung \'84Bestellung im ERP vorhanden?\'93,\
-- idempotency_key verhindert Doppelbuchungen (FA-36).\
CREATE TABLE erp_order (\
  erp_order_number  VARCHAR(30)   NOT NULL,           -- z. B. ERP-2026-000123\
  source_order_id   INT           NOT NULL,\
  idempotency_key   VARCHAR(100)  NOT NULL,\
  customer_id       VARCHAR(20)   NOT NULL,\
  branch_id         INT           NULL,\
  delivery_date     DATE          NOT NULL,\
  received_at       DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,\
  CONSTRAINT pk_erp_order PRIMARY KEY (erp_order_number),\
  CONSTRAINT uq_erp_source_order UNIQUE (source_order_id),\
  CONSTRAINT uq_erp_idempotency UNIQUE (idempotency_key)\
) ENGINE = InnoDB;\
\
-- Positionen eines ERP-Auftrags. Der Gesamtbetrag wird nicht gespeichert,\
-- sondern in v_erp_order_total berechnet (3. Normalform).\
CREATE TABLE erp_order_item (\
  erp_order_number  VARCHAR(30)    NOT NULL,\
  position          INT            NOT NULL,\
  article_number    VARCHAR(20)    NOT NULL,\
  quantity          DECIMAL(10,2)  NOT NULL,\
  unit              VARCHAR(20)    NOT NULL,\
  unit_price        DECIMAL(10,2)  NOT NULL,\
  CONSTRAINT pk_erp_order_item PRIMARY KEY (erp_order_number, position),\
  CONSTRAINT ck_erp_item_quantity CHECK (quantity > 0),\
  CONSTRAINT fk_erp_item_order FOREIGN KEY (erp_order_number)\
    REFERENCES erp_order (erp_order_number)\
    ON DELETE CASCADE\
) ENGINE = InnoDB;\
\
CREATE VIEW v_erp_order_total AS\
SELECT\
  erp_order_number,\
  SUM(quantity * unit_price) AS total_net\
FROM erp_order_item\
GROUP BY erp_order_number;}