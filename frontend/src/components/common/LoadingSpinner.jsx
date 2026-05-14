function LoadingSpinner({ text = "Loading..." }) {
  return (
    <div className="flex min-h-[250px] items-center justify-center">
      <div className="text-center">
        <div className="mx-auto h-10 w-10 animate-spin rounded-full border-4 border-gray-200 border-t-blue-600"></div>
        <p className="mt-3 text-sm text-gray-500">{text}</p>
      </div>
    </div>
  );
}

export default LoadingSpinner;