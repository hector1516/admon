-- Migration: clean up duplicate inactive purchases
-- Removes inactive rows that are duplicates (same platform + normalized description)
-- Keeps only the most recent active row per unique description

DELETE FROM HUB_Compras
WHERE Activo = 0
  AND Id NOT IN (
      SELECT MAX(Id)
      FROM HUB_Compras
      GROUP BY Plataforma, Descripcion
  );
