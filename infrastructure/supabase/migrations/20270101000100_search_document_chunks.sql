
CREATE OR REPLACE FUNCTION public.search_document_chunks(
    search_query text,
    match_count integer,
    filter_organization_id uuid,
    filter_knowledge_base_id uuid DEFAULT NULL::uuid
)
RETURNS TABLE(
    id uuid,
    document_id uuid,
    chunk_index integer,
    content text,
    metadata jsonb,
    rank real,
    start_offset integer,
    end_offset integer,
    filename text
)
LANGUAGE sql
STABLE
AS $function$
    SELECT
        dc.id,
        dc.document_id,
        dc.chunk_index,
        dc.content,
        dc.metadata,
        ts_rank_cd(
            dc.content_tsv,
            websearch_to_tsquery('english', search_query)
        ) AS rank,
        dc.start_offset,
        dc.end_offset,
        d.filename
    FROM public.document_chunks AS dc
    INNER JOIN public.documents AS d
        ON d.id = dc.document_id
    WHERE
        dc.organization_id = filter_organization_id
        AND (
            filter_knowledge_base_id IS NULL
            OR d.knowledge_base_id = filter_knowledge_base_id
        )
        AND dc.content_tsv @@ websearch_to_tsquery(
            'english',
            search_query
        )
    ORDER BY rank DESC
    LIMIT LEAST(GREATEST(match_count, 1), 50);
$function$;
