import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import toast from 'react-hot-toast';
import useAuthStore from '../store/authStore';
import LoadingSpinner from '../components/common/LoadingSpinner';

export default function Signup() {
  const navigate = useNavigate();
  const { signup, isLoading, error, clearError } = useAuthStore();
  const { register, handleSubmit, formState: { errors } } = useForm();

  const onSubmit = async (data) => {
    try {
      clearError();
      await signup({ name: data.name, email: data.email, password: data.password, company_name: data.company_name });
      toast.success('Account created!');
      navigate('/');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Signup failed');
    }
  };

  return (
    <div className="min-h-screen flex bg-brand-950">
      {/* Left Panel */}
      <div className="hidden lg:flex lg:w-[50%] relative overflow-hidden">
        <div className="absolute inset-0 bg-brand-gradient" />
        <div className="absolute inset-0 dot-pattern opacity-20" />
        <div className="absolute top-20 right-20 w-72 h-72 rounded-full bg-brand-400/10 blur-3xl animate-float" />
        <div className="absolute bottom-32 left-10 w-96 h-96 rounded-full bg-brand-300/8 blur-3xl animate-float" style={{ animationDelay: '3s' }} />
        <div className="absolute -bottom-20 -right-20 w-80 h-80 rounded-full border border-white/5" />

        <div className="relative z-10 flex flex-col justify-center px-16 xl:px-24 text-white max-w-2xl">
          <div className="flex items-center gap-3 mb-16">
            <div className="h-12 w-12 rounded-2xl bg-white/10 backdrop-blur-sm flex items-center justify-center border border-white/20">
              <span className="text-2xl font-bold">B</span>
            </div>
            <span className="text-2xl font-bold tracking-tight">BillFlow</span>
          </div>

          <h1 className="font-display text-5xl xl:text-6xl font-bold leading-[1.1] mb-6">
            Start billing{' '}
            <span className="italic text-brand-300">smarter</span>{' '}
            today
          </h1>
          <p className="text-lg text-brand-200/80 leading-relaxed max-w-lg">
            Join thousands of businesses using AI-powered invoicing and GST-compliant billing.
          </p>

          <div className="mt-14 space-y-4">
            {['GST compliant invoicing', 'AI-powered insights', 'Razorpay payments', 'Free forever plan'].map((f, i) => (
              <div key={i} className="flex items-center gap-3">
                <div className="h-6 w-6 rounded-full bg-brand-400/20 flex items-center justify-center">
                  <svg className="h-3 w-3 text-brand-200" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                  </svg>
                </div>
                <span className="text-sm text-brand-200/70">{f}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Right Panel */}
      <div className="flex-1 flex items-center justify-center px-6 sm:px-12 bg-white">
        <div className="w-full max-w-[400px]">
          <div className="lg:hidden flex items-center gap-2.5 mb-10">
            <div className="h-10 w-10 rounded-xl bg-brand-gradient flex items-center justify-center shadow-purple">
              <span className="text-white font-bold text-lg">B</span>
            </div>
            <span className="text-xl font-bold text-brand-950">BillFlow</span>
          </div>

          <h2 className="text-2xl font-bold text-surface-900 tracking-tight">Create your account</h2>
          <p className="mt-2 text-sm text-surface-400">Free forever. No credit card needed.</p>

          {error && (
            <div className="mt-5 p-3.5 rounded-xl bg-red-50 border border-red-100">
              <p className="text-sm text-red-600">{error}</p>
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="mt-8 space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="input-label">Name</label>
                <input type="text" className={`input-field ${errors.name ? 'border-red-300' : ''}`}
                  placeholder="John" {...register('name', { required: 'Required' })} />
              </div>
              <div>
                <label className="input-label">Company</label>
                <input type="text" className={`input-field ${errors.company_name ? 'border-red-300' : ''}`}
                  placeholder="Acme Inc" {...register('company_name', { required: 'Required' })} />
              </div>
            </div>
            <div>
              <label className="input-label">Email</label>
              <input type="email" className={`input-field ${errors.email ? 'border-red-300' : ''}`}
                placeholder="you@company.com" {...register('email', { required: 'Required', pattern: { value: /^\S+@\S+$/i, message: 'Invalid' } })} />
            </div>
            <div>
              <label className="input-label">Password</label>
              <input type="password" className={`input-field ${errors.password ? 'border-red-300' : ''}`}
                placeholder="Min 8 characters" {...register('password', { required: 'Required', minLength: { value: 8, message: 'Min 8 chars' } })} />
            </div>
            <button type="submit" disabled={isLoading} className="btn-primary w-full py-3 text-[15px] mt-2">
              {isLoading ? <LoadingSpinner size="sm" className="mr-2" /> : null}
              {isLoading ? 'Creating...' : 'Create free account'}
            </button>
          </form>

          <p className="mt-3 text-[11px] text-center text-surface-400">
            By signing up you agree to our <a href="#" className="text-brand-500">Terms</a> & <a href="#" className="text-brand-500">Privacy</a>
          </p>
          <p className="mt-6 text-center text-sm text-surface-400">
            Already have an account? <Link to="/login" className="font-semibold text-brand-500 hover:text-brand-600">Sign in</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
