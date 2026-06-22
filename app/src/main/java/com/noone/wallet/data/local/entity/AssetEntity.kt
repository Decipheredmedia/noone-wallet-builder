package com.noone.wallet.data.local.entity

import androidx.room.Entity
import androidx.room.PrimaryKey

@Entity(tableName = "assets")
data class AssetEntity(
    @PrimaryKey val id: String,
    val name: String,
    val symbol: String,
    val iconUrl: String,
    val balance: String,   // stored as plain string to avoid floating-point issues
    val priceUsd: String,
    val change24hPercent: Double,
    val updatedAt: Long,
)
