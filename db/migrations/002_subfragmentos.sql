-- 002_subfragmentos.sql
-- Small-to-big (experimento A, fase 4c): las letras de los apartados largos se indexan como
-- subfragmentos en una tabla aparte; un acierto en un hijo suma al padre y se devuelve el
-- PADRE completo (los ids de `fragmentos` no cambian).
-- Se ejecuta a mano en el SQL Editor de Neon (primero en la rama "development"), DESPUÉS de la
-- 001. Después se cargan los hijos con `uv run python scripts/ingest_subfragmentos.py`.
-- Una sola pasada: si hay que repetirla, borra antes la función y la tabla
--   (drop function buscar_fragmentos_con_hijos(vector, int, text[]); drop table subfragmentos;).

create table subfragmentos (
    id text primary key,                 -- 'art-5-ap-1#c' (o '#a2' si el fragmento tiene dos listas)
    padre_id text not null references fragmentos (id) on delete cascade,
    letra text not null,
    texto text not null,                 -- texto ORIGINAL de la letra (sin cabecera)
    embedding vector(1024) not null,
    modelo_embedding text not null,
    hash_contenido text not null,        -- sha256(modelo + texto embebido): detecta cambios
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index subfragmentos_padre_idx on subfragmentos (padre_id);
create index subfragmentos_embedding_hnsw
    on subfragmentos using hnsw (embedding vector_cosine_ops);

-- Misma salida que buscar_fragmentos. Similitud de un padre = máx(padre, sus hijos).
-- Candidatos: los `match_count` mejores padres y los `match_count` mejores hijos (mapeados a su
-- padre). Un padre del top `match_count` por máximo entra por su propio embedding o por el de
-- su mejor hijo, así que la unión basta (exacto salvo la aproximación de HNSW).
-- Mismo ajuste de HNSW que en la 001, según la versión de pgvector (ver allí el porqué).
do $migracion$
declare
    version_vector text;
    ajuste text;
begin
    select extversion into version_vector from pg_extension where extname = 'vector';

    if string_to_array(version_vector, '.')::int[] >= array[0, 8] then
        ajuste := 'set hnsw.iterative_scan = relaxed_order';
    else
        ajuste := 'set hnsw.ef_search = 100';
    end if;

    execute format($f$
        create function buscar_fragmentos_con_hijos(
            query_embedding vector(1024),
            match_count int default 5,
            tipos text[] default null
        )
        returns table (
            id text,
            tipo text,
            numero text,
            apartado text,
            titulo_articulo text,
            capitulo text,
            texto text,
            cita text,
            url_fuente text,
            similitud double precision
        )
        language sql stable
        %s
        as $body$
            with padres as materialized (
                select f.id as padre_id, f.embedding <=> query_embedding as distancia
                from fragmentos f
                where tipos is null or f.tipo = any(tipos)
                order by f.embedding <=> query_embedding
                limit match_count
            ),
            hijos as materialized (
                select s.padre_id, s.embedding <=> query_embedding as distancia
                from subfragmentos s
                join fragmentos f on f.id = s.padre_id
                where tipos is null or f.tipo = any(tipos)
                order by s.embedding <=> query_embedding
                limit match_count
            ),
            mejores as (
                select m.padre_id, min(m.distancia) as distancia
                from (select * from padres union all select * from hijos) m
                group by m.padre_id
                order by min(m.distancia)
                limit match_count
            )
            select f.id, f.tipo, f.numero, f.apartado, f.titulo_articulo, f.capitulo,
                   f.texto, f.cita, f.url_fuente,
                   (1 - b.distancia)::double precision as similitud
            from mejores b
            join fragmentos f on f.id = b.padre_id
            order by b.distancia
        $body$
    $f$, ajuste);
end
$migracion$;
