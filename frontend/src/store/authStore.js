import { create } from 'zustand';
import { authAPI } from '../services/api';

const useAuthStore = create((set, get) => ({
  user: JSON.parse(localStorage.getItem('user') || 'null'),
  accessToken: localStorage.getItem('access_token') || null,
  refreshToken: localStorage.getItem('refresh_token') || null,
  isAuthenticated: !!localStorage.getItem('access_token'),
  isLoading: false,
  error: null,

  login: async (credentials) => {
    set({ isLoading: true, error: null });
    try {
      const response = await authAPI.login(credentials);
      const { access_token, refresh_token } = response.data;

      localStorage.setItem('access_token', access_token);
      localStorage.setItem('refresh_token', refresh_token);

      set({
        accessToken: access_token,
        refreshToken: refresh_token,
        isAuthenticated: true,
        isLoading: false,
        error: null,
      });

      // Fetch user profile after login
      const profileRes = await authAPI.getProfile();
      const user = profileRes.data;
      localStorage.setItem('user', JSON.stringify(user));
      set({ user });

      return response.data;
    } catch (error) {
      const message = error.response?.data?.detail || 'Login failed. Please check your credentials.';
      set({ isLoading: false, error: message, isAuthenticated: false });
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      throw error;
    }
  },

  signup: async (data) => {
    set({ isLoading: true, error: null });
    try {
      const response = await authAPI.signup(data);
      const { access_token, refresh_token } = response.data;

      localStorage.setItem('access_token', access_token);
      localStorage.setItem('refresh_token', refresh_token);

      set({
        accessToken: access_token,
        refreshToken: refresh_token,
        isAuthenticated: true,
        isLoading: false,
        error: null,
      });

      // Fetch user profile after signup
      const profileRes = await authAPI.getProfile();
      const user = profileRes.data;
      localStorage.setItem('user', JSON.stringify(user));
      set({ user });

      return response.data;
    } catch (error) {
      const message = error.response?.data?.detail || 'Signup failed. Please try again.';
      set({ isLoading: false, error: message, isAuthenticated: false });
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      throw error;
    }
  },

  logout: () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('user');

    set({
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
      error: null,
    });
  },

  updateUser: (userData) => {
    localStorage.setItem('user', JSON.stringify(userData));
    set({ user: userData });
  },

  clearError: () => set({ error: null }),

  fetchProfile: async () => {
    try {
      const response = await authAPI.getProfile();
      const user = response.data;
      localStorage.setItem('user', JSON.stringify(user));
      set({ user });
      return user;
    } catch (error) {
      if (error.response?.status === 401) {
        get().logout();
      }
      throw error;
    }
  },
}));

export default useAuthStore;
