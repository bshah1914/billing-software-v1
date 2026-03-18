import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import toast from 'react-hot-toast';
import useAuthStore from '../store/authStore';
import LoadingSpinner from '../components/common/LoadingSpinner';

export default function Login() {
  const navigate = useNavigate();
  const { login, isLoading, error, clearError } = useAuthStore();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm();

  const onSubmit = async (data) => {
    try {
      clearError();
      await login({ email: data.email, password: data.password });
      toast.success('Welcome back!');
      navigate('/');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Login failed');
    }
  };

  return (
    <div className="min-h-screen flex bg-brand-950">
      {/* Left Panel - Immersive Purple */}
      <div className="hidden lg:flex lg:w-[50%] relative overflow-hidden">
        {/* Animated background */}
        <div className="absolute inset-0 bg-brand-gradient" />
        <div className="absolute inset-0 dot-pattern opacity-20" />

        {/* Floating orbs */}
        <div className="absolute top-20 right-20 w-72 h-72 rounded-full bg-brand-400/10 blur-3xl animate-float" />
        <div className="absolute bottom-32 left-10 w-96 h-96 rounded-full bg-brand-300/8 blur-3xl animate-float" style={{ animationDelay: '3s' }} />
        <div className="absolute top-1/2 right-1/3 w-40 h-40 rounded-full bg-white/5 blur-2xl animate-pulse-slow" />

        {/* Decorative circles */}
        <div className="absolute -bottom-20 -right-20 w-80 h-80 rounded-full border border-white/5" />
        <div className="absolute -bottom-10 -right-10 w-60 h-60 rounded-full border border-white/5" />
        <div className="absolute top-10 left-10 w-20 h-20 rounded-full border border-white/10" />

        <div className="relative z-10 flex flex-col justify-center px-16 xl:px-24 text-white max-w-2xl">
          {/* Logo */}
          <div className="flex items-center gap-3 mb-16">
            <div className="h-12 w-12 rounded-2xl bg-white/10 backdrop-blur-sm flex items-center justify-center border border-white/20">
              <span className="text-2xl font-bold">B</span>
            </div>
            <span className="text-2xl font-bold tracking-tight">BillFlow</span>
          </div>

          <h1 className="font-display text-5xl xl:text-6xl font-bold leading-[1.1] mb-6">
            Billing made{' '}
            <span className="italic text-brand-300">beautifully</span>{' '}
            simple
          </h1>
          <p className="text-lg text-brand-200/80 leading-relaxed max-w-lg">
            Professional invoicing, GST compliance, and AI-powered insights for modern Indian businesses.
          </p>

          {/* Social proof */}
          <div className="mt-16 flex items-center gap-6">
            <div className="flex -space-x-3">
              {['S', 'A', 'R', 'P', 'M'].map((letter, i) => (
                <div
                  key={i}
                  className="h-10 w-10 rounded-full flex items-center justify-center text-xs font-bold text-white border-2 border-brand-900"
                  style={{ background: `hsl(${270 + i * 15}, 60%, ${45 + i * 5}%)` }}
                >
                  {letter}
                </div>
              ))}
            </div>
            <div>
              <div className="flex items-center gap-1 mb-0.5">
                {[...Array(5)].map((_, i) => (
                  <svg key={i} className="h-4 w-4 text-yellow-400" fill="currentColor" viewBox="0 0 20 20">
                    <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                  </svg>
                ))}
              </div>
              <p className="text-sm text-brand-300">Trusted by 2,000+ businesses</p>
            </div>
          </div>

          {/* Stats */}
          <div className="mt-12 grid grid-cols-3 gap-8">
            {[
              { value: '50K+', label: 'Invoices created' },
              { value: '₹12Cr+', label: 'Processed' },
              { value: '99.9%', label: 'Uptime' },
            ].map((stat) => (
              <div key={stat.label}>
                <p className="text-2xl font-bold text-white">{stat.value}</p>
                <p className="text-xs text-brand-300/70 mt-1">{stat.label}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Right Panel - Login Form */}
      <div className="flex-1 flex items-center justify-center px-6 sm:px-12 bg-white">
        <div className="w-full max-w-[400px]">
          {/* Mobile Logo */}
          <div className="lg:hidden flex items-center gap-2.5 mb-10">
            <div className="h-10 w-10 rounded-xl bg-brand-gradient flex items-center justify-center shadow-purple">
              <span className="text-white font-bold text-lg">B</span>
            </div>
            <span className="text-xl font-bold text-brand-950">BillFlow</span>
          </div>

          <h2 className="text-2xl font-bold text-surface-900 tracking-tight">Welcome back</h2>
          <p className="mt-2 text-sm text-surface-400">Sign in to manage your business</p>

          {error && (
            <div className="mt-5 p-3.5 rounded-xl bg-red-50 border border-red-100">
              <p className="text-sm text-red-600">{error}</p>
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="mt-8 space-y-5">
            <div>
              <label className="input-label">Email</label>
              <input
                type="email"
                autoComplete="email"
                className={`input-field ${errors.email ? 'border-red-300 focus:ring-red-500' : ''}`}
                placeholder="you@company.com"
                {...register('email', {
                  required: 'Email is required',
                  pattern: { value: /^\S+@\S+$/i, message: 'Invalid email' },
                })}
              />
              {errors.email && <p className="input-error">{errors.email.message}</p>}
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="input-label mb-0">Password</label>
                <Link to="/forgot-password" className="text-xs font-semibold text-brand-500 hover:text-brand-600 transition-colors">
                  Forgot?
                </Link>
              </div>
              <input
                type="password"
                autoComplete="current-password"
                className={`input-field ${errors.password ? 'border-red-300' : ''}`}
                placeholder="Enter your password"
                {...register('password', {
                  required: 'Password is required',
                  minLength: { value: 6, message: 'Min 6 characters' },
                })}
              />
              {errors.password && <p className="input-error">{errors.password.message}</p>}
            </div>

            <button type="submit" disabled={isLoading} className="btn-primary w-full py-3 text-[15px]">
              {isLoading ? <LoadingSpinner size="sm" className="mr-2" /> : null}
              {isLoading ? 'Signing in...' : 'Sign in'}
            </button>
          </form>

          <div className="mt-6">
            <div className="relative">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-surface-100" />
              </div>
              <div className="relative flex justify-center text-xs">
                <span className="px-3 bg-white text-surface-400">or</span>
              </div>
            </div>
            <button className="mt-4 w-full btn-outline py-2.5 gap-3">
              <svg className="h-5 w-5" viewBox="0 0 24 24">
                <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z" fill="#4285F4" />
                <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853" />
                <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="#FBBC05" />
                <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335" />
              </svg>
              <span className="text-sm font-medium text-surface-700">Continue with Google</span>
            </button>
          </div>

          <p className="mt-8 text-center text-sm text-surface-400">
            Don't have an account?{' '}
            <Link to="/signup" className="font-semibold text-brand-500 hover:text-brand-600 transition-colors">
              Sign up free
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
