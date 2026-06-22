package com.noone.wallet.presentation.home

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.noone.wallet.domain.model.Asset
import com.noone.wallet.domain.model.Wallet
import com.noone.wallet.domain.repository.WalletRepository
import com.noone.wallet.domain.usecase.wallet.GetWalletUseCase
import com.noone.wallet.util.Result
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.launchIn
import kotlinx.coroutines.flow.onEach
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import javax.inject.Inject

data class HomeUiState(
    val isLoading: Boolean = true,
    val wallet: Wallet? = null,
    val assets: List<Asset> = emptyList(),
    val totalBalanceUsd: Double = 0.0,
    val error: String? = null,
)

@HiltViewModel
class HomeViewModel @Inject constructor(
    private val walletRepository: WalletRepository,
    private val getWalletUseCase: GetWalletUseCase,
) : ViewModel() {

    private val _uiState = MutableStateFlow(HomeUiState())
    val uiState: StateFlow<HomeUiState> = _uiState.asStateFlow()

    init {
        observeWallet()
        observeAssets()
        refresh()
    }

    private fun observeWallet() {
        getWalletUseCase().onEach { wallet ->
            _uiState.update { it.copy(wallet = wallet) }
        }.launchIn(viewModelScope)
    }

    private fun observeAssets() {
        walletRepository.getAssets().onEach { assets ->
            val total = assets.sumOf { it.balanceUsd.toDouble() }
            _uiState.update { it.copy(assets = assets, totalBalanceUsd = total, isLoading = false) }
        }.launchIn(viewModelScope)
    }

    fun refresh() {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, error = null) }
            when (val result = walletRepository.refreshAssets()) {
                is Result.Error -> _uiState.update {
                    it.copy(isLoading = false, error = result.message)
                }
                else -> _uiState.update { it.copy(isLoading = false) }
            }
        }
    }

    fun clearError() {
        _uiState.update { it.copy(error = null) }
    }
}
