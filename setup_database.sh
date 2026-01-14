#!/bin/bash
# Database Setup Script for Multibagger Finder

echo "Setting up Multibagger Finder Database..."

# Check if PostgreSQL is installed
if ! command -v psql &> /dev/null; then
    echo "Error: PostgreSQL is not installed. Please install PostgreSQL first."
    exit 1
fi

# Database configuration
DB_NAME="multibagger_finder"
DB_USER="${DB_USER:-postgres}"

echo "Creating database: $DB_NAME"
createdb -U "$DB_USER" "$DB_NAME" 2>/dev/null || echo "Database may already exist"

echo "Running schema creation..."
psql -U "$DB_USER" -d "$DB_NAME" -f database/schema.sql

if [ $? -eq 0 ]; then
    echo "✅ Database setup completed successfully!"
    echo "You can now run the data ingestion pipeline."
else
    echo "❌ Database setup failed. Please check the error messages above."
    exit 1
fi

