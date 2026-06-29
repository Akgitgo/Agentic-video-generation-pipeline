import {useCurrentFrame, interpolate} from 'remotion';
import {Img, staticFile} from 'remotion';

export const Scene01CandidLaugh: React.FC = () => {
  const frame = useCurrentFrame();
  
  // Fade out transition for last 30 frames (1 second)
  const opacity = interpolate(
    frame,
    [120, 150], // Fade out over last 30 frames
    [1, 0],
    {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}
  );

  return (
    <div style={{width: '100%', height: '100%', position: 'relative'}}>
      <div style={{opacity}}>
        <Img 
          src={staticFile("img_10_candid_laugh.jpg")} 
          style={{width: '100%', height: '100%', objectFit: 'cover'}}
        />
      </div>
    </div>
  );
};