CREATE TABLE IF NOT EXISTS public.ventas_tiempo_real (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  order_id INT,
  producto TEXT,
  tienda TEXT,
  cantidad INT,
  precio NUMERIC,
  monto NUMERIC,
  timestamp TEXT
);