package com.noone.wallet.di

import com.noone.wallet.data.repository.PreferencesRepositoryImpl
import com.noone.wallet.data.repository.TransactionRepositoryImpl
import com.noone.wallet.data.repository.WalletRepositoryImpl
import com.noone.wallet.domain.repository.PreferencesRepository
import com.noone.wallet.domain.repository.TransactionRepository
import com.noone.wallet.domain.repository.WalletRepository
import dagger.Binds
import dagger.Module
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import javax.inject.Singleton

@Module
@InstallIn(SingletonComponent::class)
abstract class RepositoryModule {

    @Binds
    @Singleton
    abstract fun bindWalletRepository(impl: WalletRepositoryImpl): WalletRepository

    @Binds
    @Singleton
    abstract fun bindTransactionRepository(impl: TransactionRepositoryImpl): TransactionRepository

    @Binds
    @Singleton
    abstract fun bindPreferencesRepository(impl: PreferencesRepositoryImpl): PreferencesRepository
}
