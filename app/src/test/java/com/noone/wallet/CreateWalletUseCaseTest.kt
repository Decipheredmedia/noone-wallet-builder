package com.noone.wallet

import com.noone.wallet.domain.usecase.wallet.CreateWalletUseCase
import com.noone.wallet.domain.repository.WalletRepository
import com.noone.wallet.util.Result
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertTrue
import org.junit.Test
import org.mockito.kotlin.mock
import org.mockito.kotlin.whenever

class CreateWalletUseCaseTest {

    private val repository: WalletRepository = mock()
    private val useCase = CreateWalletUseCase(repository)

    @Test
    fun `returns error when password is too short`() = runTest {
        val result = useCase("My Wallet", "1234567") // 7 chars < 8
        assertTrue(result is Result.Error)
    }
}
