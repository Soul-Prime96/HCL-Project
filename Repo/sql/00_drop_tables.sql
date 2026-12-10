-- Drop star schema tables in dependency order (fact table first, then dimensions).
-- Safe to run when tables do not exist if executed via Python error-handling or after initial create.

DROP TABLE FACT_FLIGHTS CASCADE CONSTRAINTS PURGE;
DROP TABLE DIM_CANCELLATION_REASON CASCADE CONSTRAINTS PURGE;
DROP TABLE DIM_DATE CASCADE CONSTRAINTS PURGE;
DROP TABLE DIM_AIRPORT CASCADE CONSTRAINTS PURGE;
DROP TABLE DIM_AIRLINE CASCADE CONSTRAINTS PURGE;
