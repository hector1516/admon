-- 0068_indexes_asistencia.sql — Índices para asistencia (semanal/mensual) y reportes
-- Solo crea índices, no altera estructura de tablas.

GO

-- Reportes firmados por rango de fechas (asistencia)
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_ReportesServicio_Firmados_Fechas' AND object_id = OBJECT_ID('ReportesServicio'))
    CREATE NONCLUSTERED INDEX IX_ReportesServicio_Firmados_Fechas
    ON ReportesServicio(Estatus, FechaHoraInicio, FechaHoraFin)
    INCLUDE (Tecnico, IdReporte, TiempoTraslado, TiempoComida, Fecha);
GO

-- Reportes ordenados por fecha (listado admon)
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_ReportesServicio_Fecha_Id' AND object_id = OBJECT_ID('ReportesServicio'))
    CREATE NONCLUSTERED INDEX IX_ReportesServicio_Fecha_Id
    ON ReportesServicio(Fecha DESC, IdReporte DESC);
GO

-- Presencia de red por dispositivo y fecha
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_NetworkPresence_Dispositivo_Fecha' AND object_id = OBJECT_ID('HUB_NetworkPresence'))
    CREATE NONCLUSTERED INDEX IX_NetworkPresence_Dispositivo_Fecha
    ON HUB_NetworkPresence(IdDispositivo, FechaHora);
GO

-- Dispositivos por usuario
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_NetworkDevices_Usuario' AND object_id = OBJECT_ID('HUB_NetworkDevices'))
    CREATE NONCLUSTERED INDEX IX_NetworkDevices_Usuario
    ON HUB_NetworkDevices(IdUsuario, Activo);
GO

-- ReportesServicioTecnicos por reporte
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_ReportesServicioTecnicos_Reporte' AND object_id = OBJECT_ID('ReportesServicioTecnicos'))
    CREATE NONCLUSTERED INDEX IX_ReportesServicioTecnicos_Reporte
    ON ReportesServicioTecnicos(IdReporte);
GO

PRINT '0068_indexes_asistencia.sql aplicada';
GO