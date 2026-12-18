-- Anzahl Stammdaten. Erwartet: 50 customer, 98 postal_area, 83 customer_branch, 100 article    
USE order_processing;
SELECT COUNT(*) FROM customer;
SELECT COUNT(*) FROM postal_area;
SELECT COUNT(*) FROM customer_branch;
SELECT COUNT(*) FROM article;

-- Historische Bestellungen: Anzahl
-- Erwartet: 500 erp_order, 2485 erp_order_items
USE erp_simulation;
SELECT COUNT(*) FROM erp_order;
SELECT COUNT(*) FROM erp_order_item;

-- Bestellungen mit unbekanntem Kunden
-- Erwartetes Ergebnis: keine Zeilen
USE erp_simulation;

SELECT eo.erp_order_number, eo.customer_id
FROM erp_order eo
LEFT JOIN order_processing.customer c ON c.customer_id = eo.customer_id
WHERE c.customer_id IS NULL;

-- Positionen mit unbekanntem Artikel
-- Erwartetes Ergebnis: keine Zeilen
USE erp_simulation;
SELECT eoi.erp_order_number, eoi.position, eoi.article_number
FROM erp_order_item eoi
LEFT JOIN order_processing.article a ON a.article_number = eoi.article_number
WHERE a.article_number IS NULL;


-- Bestellungen ohne Positionen suchen
-- Erwartetes Ergebnis: keine Zeilen
USE erp_simulation;
SELECT eo.erp_order_number, eo.customer_id, eo.received_at
FROM erp_order eo
LEFT JOIN erp_order_item eoi
  ON eoi.erp_order_number = eo.erp_order_number
WHERE eoi.erp_order_number IS NULL;

-- Lieferort gehört zu einem anderen Kunden
-- Erwartetes Ergebnis: keine Zeilen
USE erp_simulation;
SELECT eo.erp_order_number, eo.customer_id, cb.customer_id AS kunde_der_niederlassung
FROM erp_order eo
JOIN order_processing.customer_branch cb ON cb.branch_id = eo.branch_id
WHERE cb.customer_id <> eo.customer_id;