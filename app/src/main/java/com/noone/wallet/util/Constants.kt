package com.noone.wallet.util

object Constants {
    // Datastore file name
    const val USER_PREFERENCES_FILE = "user_preferences"

    // Database
    const val DATABASE_NAME = "wallet_database"
    const val DATABASE_VERSION = 1

    // Network — replace with your actual backend URL before release
    const val BASE_URL = "https://api.example.com/wallet/"
    const val NETWORK_TIMEOUT_SECONDS = 30L

    // Security
    const val MIN_PASSWORD_LENGTH = 8
    const val SEED_PHRASE_WORD_COUNT_12 = 12
    const val SEED_PHRASE_WORD_COUNT_24 = 24

    // Pagination
    const val PAGE_SIZE = 20

    // Date / Time
    const val DATE_FORMAT = "MMM d, yyyy"
    const val DATETIME_FORMAT = "MMM d, yyyy HH:mm"
}
