-- Migración: tabla HUB_Guardias para rol de guardias de fin de semana.
IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'HUB_Guardias')
BEGIN
    CREATE TABLE HUB_Guardias (
        Id INT IDENTITY(1,1) PRIMARY KEY,
        FechaInicio DATE NOT NULL,
        FechaFin DATE NOT NULL,
        IdUsuario INT NOT NULL,
        Tipo VARCHAR(20) NOT NULL DEFAULT 'fin_semana',
        Notas NVARCHAR(500) NULL,
        CreadoPor INT NULL,
        Creado DATETIME NOT NULL DEFAULT GETDATE(),
        Modificado DATETIME NULL,
        CONSTRAINT FK_Guardias_Usuario FOREIGN KEY (IdUsuario) REFERENCES HUB_Users(Id)
    );
    CREATE INDEX IX_Guardias_Fecha ON HUB_Guardias(FechaInicio, FechaFin);
    CREATE INDEX IX_Guardias_Usuario ON HUB_Guardias(IdUsuario);
END
GO

