package com.noone.wallet.di

import android.content.Context
import androidx.room.Room
import com.noone.wallet.data.local.dao.TransactionDao
import com.noone.wallet.data.local.dao.WalletDao
import com.noone.wallet.data.local.database.WalletDatabase
import com.noone.wallet.util.Constants
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.qualifiers.ApplicationContext
import dagger.hilt.components.SingletonComponent
import javax.inject.Singleton

@Module
@InstallIn(SingletonComponent::class)
object DatabaseModule {

    @Provides
    @Singleton
    fun provideDatabase(@ApplicationContext context: Context): WalletDatabase =
        Room.databaseBuilder(context, WalletDatabase::class.java, Constants.DATABASE_NAME)
            .fallbackToDestructiveMigration()
            .build()

    @Provides
    fun provideWalletDao(db: WalletDatabase): WalletDao = db.walletDao()

    @Provides
    fun provideTransactionDao(db: WalletDatabase): TransactionDao = db.transactionDao()
}
