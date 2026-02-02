-- SafeRide V2 Database Initialization Script
-- This script runs when the PostgreSQL container is first created

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create custom types
DO $$ BEGIN
    CREATE TYPE ride_status AS ENUM (
        'pending',
        'enrolling',
        'active',
        'paused',
        'alert',
        'emergency',
        'completed',
        'cancelled'
    );
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE threat_level AS ENUM (
        'safe',
        'low',
        'medium',
        'high',
        'critical'
    );
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE speaker_role AS ENUM (
        'passenger',
        'driver',
        'unknown'
    );
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Grant permissions
GRANT ALL PRIVILEGES ON DATABASE saferide TO saferide;

-- Log initialization
DO $$
BEGIN
    RAISE NOTICE 'SafeRide V2 database initialized successfully';
END $$;
