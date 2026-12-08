SELECT
    COUNT(*) AS total_chunks,
    COUNT(DISTINCT document_id) AS total_dokumen
FROM chunks;

SELECT
    d.document_type,
    COUNT(DISTINCT d.id) AS jumlah_dokumen,
    COUNT(c.id) AS jumlah_chunks
FROM dokumen d
LEFT JOIN chunks c
    ON d.id = c.document_id
GROUP BY d.document_type
ORDER BY d.document_type;

SELECT
    COUNT(*) AS total_chunks,
    COUNT(DISTINCT document_id) AS total_dokumen
FROM chunks;



