-- One-time cleanup for an existing warehouse; no source or fact data is deleted.
USE [main-db];
GO

DROP VIEW IF EXISTS gold.v_clustering_feature_matrix;
GO
